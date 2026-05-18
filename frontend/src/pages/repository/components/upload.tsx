import * as api from '@/api'
import IconUpload from '@/assets/repository/upload.svg'
import { configState } from '@/store/config'
import { Select, Upload, UploadFile, UploadProps } from 'antd'
import { forwardRef, useImperativeHandle, useState, useEffect } from 'react'
import styles from './upload.module.scss'

const ACCEPT_EXTENSIONS = '.pdf,.docx,.doc,.xlsx,.xls,.txt,.md,.markdown,.json,.py,.js,.java,.c,.cpp,.h,.php,.go,.ts,.sh,.cs,.kt,.sql'

export type RepositoryUploadRef = {
  submit: () => Promise<void>
}

export type RepositoryUploadProps = UploadProps & {
  folderId?: number
  folders: API.Folder[]
}

export default forwardRef<RepositoryUploadRef, RepositoryUploadProps>(
  function RepositoryUpload(props: RepositoryUploadProps, ref) {
    const { folderId, folders, ...otherProps } = props
    const MAX_SIZE = Number(import.meta.env.VITE_MAX_FILE_SIZE || 50)
    const MAX_COUNT = Number(import.meta.env.VITE_MAX_FILE_COUNT || 10)

    const [fileList, setFileList] = useState<UploadFile[]>([])
    const [targetFolderId, setTargetFolderId] = useState<number | undefined>(
      folderId,
    )

    useEffect(() => {
      setTargetFolderId(folderId)
    }, [folderId])

    useImperativeHandle(ref, () => {
      return {
        submit: async () => {
          const pendingFiles = fileList.filter((file) => file.status !== 'done')
          if (pendingFiles.length === 0) return

          setFileList((prev) =>
            prev.map((item) => {
              if (pendingFiles.some((f) => f.uid === item.uid)) {
                return { ...item, status: 'uploading' }
              }
              return item
            }),
          )

          try {
            // 检查每个文件大小和格式
            for (const file of pendingFiles) {
              if ((file.size ?? 0) > MAX_SIZE * 1024 * 1024) {
                throw new Error(`文件 "${file.name}" 大小超过了${MAX_SIZE}MB 的上限`)
              }
              const ext = `.${file.name.split('.').pop()?.toLowerCase()}`
              if (!ACCEPT_EXTENSIONS.split(',').includes(ext)) {
                throw new Error(`不支持的文件格式: ${ext} (仅支持 pdf, docx, xlsx, txt, md 等文本格式)`)
              }
            }

            // 一次性批量上传
            await api.repository.upload({
              files: pendingFiles.map((f) => f.originFileObj as File),
              strategy: configState.chunkingStrategy,
              folder_id: targetFolderId,
              embed_provider: configState.embedProvider,
              embed_model: configState.embedModel,
              embed_api_key: configState.embedApiKey,
              embed_base_url: configState.embedBaseUrl,
            })

            setFileList((prev) =>
              prev.map((item) => {
                if (pendingFiles.some((f) => f.uid === item.uid)) {
                  return { ...item, status: 'done', url: '#' }
                }
                return item
              }),
            )
            window.$app.message.success('上传已完成')
          } catch (error: any) {
            let errorMsg = error?.message || '上传失败'
            
            // 尝试解析后端返回的详情错误 (可能是 JSON 字符串)
            const responseData = error?.response?.data
            if (responseData) {
               if (typeof responseData.detail === 'string') {
                   errorMsg = responseData.detail
               } else if (responseData.detail?.message) {
                   errorMsg = responseData.detail.message
               } else if (responseData.message) {
                   errorMsg = responseData.message
               }
            } else if (typeof errorMsg === 'string' && errorMsg.startsWith('{')) {
                try {
                    const parsed = JSON.parse(errorMsg)
                    errorMsg = parsed.detail?.message || parsed.message || errorMsg
                } catch(e) {}
            }

            setFileList((prev) =>
              prev.map((item) => {
                if (pendingFiles.some((f) => f.uid === item.uid)) {
                  return { ...item, status: 'error', response: errorMsg }
                }
                return item
              }),
            )
            window.$app.message.error(errorMsg)
            throw new Error(errorMsg)
          }
        },
      }
    })

    return (
      <div className={styles['repository-upload']}>
        <div style={{ marginBottom: 16 }}>
          <p style={{ marginBottom: 8, fontSize: 12, color: '#999' }}>上传至目录 (Target Folder):</p>
          <Select
            style={{ width: '100%' }}
            placeholder="请选择目标目录 (默认为根目录)"
            value={targetFolderId}
            onChange={(val) => setTargetFolderId(val)}
            allowClear
            options={[
              { label: '全部文档 (根目录)', value: undefined },
              ...folders.map((f) => ({ label: f.name, value: f.id })),
            ]}
          />
        </div>

        <Upload.Dragger
          {...otherProps}
          showUploadList={true}
          maxCount={MAX_COUNT}
          multiple={true}
          accept={ACCEPT_EXTENSIONS}
          fileList={fileList}
          beforeUpload={(file) => {
            const ext = `.${file.name.split('.').pop()?.toLowerCase()}`
            const isAllowed = ACCEPT_EXTENSIONS.split(',').includes(ext)
            if (!isAllowed) {
              window.$app.message.error(`不支持的文件格式: ${ext}`)
              return Upload.LIST_IGNORE
            }
            const isLtMax = file.size / 1024 / 1024 < MAX_SIZE
            if (!isLtMax) {
              window.$app.message.error(`文件大小不能超过 ${MAX_SIZE}MB`)
              return Upload.LIST_IGNORE
            }
            // 返回 false 以禁止 antd 默认的自动上传行为，改由我们手动 submit 调用 API
            return false
          }}
          onChange={(info) => {
            setFileList(info.fileList)
          }}
        >
          <img src={IconUpload} />
          <p
            className="ant-upload-text"
            style={{
              color: '#666',
            }}
          >
            拖拽文件到此 或{' '}
            <span style={{ color: '#409EFF' }}>点击上传</span>
          </p>
        </Upload.Dragger>

        <p className={styles['repository-upload__desc']}>
          支持批量文件上传。单个文件大小上限为 {MAX_SIZE}MB，单次最多支持 {MAX_COUNT} 个文件。
        </p>
      </div>
    )
  },
)
