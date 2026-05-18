import { AxiosRequestConfig, AxiosResponse, CanceledError } from 'axios'
import { ResponseError } from '../error'
import { IRequestPlugin } from './plugin'

const NETWORK_ERROR_MAP = {
  404: '请求的资源不存在 (404)',
  429: '请求过于频繁，请稍后再试',
  500: '服务器内部错误 (500)',
  502: '网关错误或后端服务正在重启 (502)',
  503: '服务不可用，请稍后再试 (503)',
  504: '网络超时 (504)',
}

export const errorToastPlugin: IRequestPlugin = {
  postinstall(instance) {
    instance.interceptors.response.use(
      (response) => response,
      (error) => {
        const response = error.response as AxiosResponse<any> | undefined
        const config = (response?.config ?? error?.config) as AxiosRequestConfig

        if (config && !config.errorToast) return Promise.reject(error)

        // CanceledError 主要来源于 repeat.ts 取消重复请求
        // 该错误不应展示给用户
        if (error instanceof CanceledError) return Promise.reject(error)

        const status = response?.status ?? ''

        // --- 重试：针对服务重启、超时进行自动拾取 ---
        const retryStatusCodes = [502, 503, 504]
        const isNetworkError = error.message === 'Network Error'

        // 只有开启了 errorToast 的请求才触发自动重试 (防止后台轮询任务死循环)
        if ((isNetworkError || retryStatusCodes.includes(status as number)) && config) {
          config._retryCount = config._retryCount || 0
          if (config._retryCount < 3) {
            config._retryCount++
            const delay = config._retryCount * 1500 // 阶梯式重试: 1.5s, 3s, 4.5s
            console.warn(`[Network] 检测到服务暂时不可用，正在进行第 ${config._retryCount} 次自动重连...`)
            return new Promise(resolve => {
              setTimeout(() => resolve(instance(config)), delay)
            })
          }
        }

        let message = ''
        if (error instanceof ResponseError) {
          message = error.message
        } else if (isNetworkError) {
          message = '无法连接到服务器，请检查后端服务是否启动 (自动重连已尝试3次)'
        } else {
          message = NETWORK_ERROR_MAP[status as keyof typeof NETWORK_ERROR_MAP] ||
            response?.data?.message ||
            response?.data?.detail ||
            response?.data?.error ||
            error.message ||
            '请求错误'
        }

        window.$app.message.error(
          typeof message === 'string' ? message : JSON.stringify(message),
        )

        return Promise.reject(error)
      },
    )
  },
}
