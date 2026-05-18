import { AxiosRequestConfig } from 'axios'
import { request } from './request'

export function list(params?: { folder_id?: number }, options?: AxiosRequestConfig) {
  return request.get<API.Repository[]>('/get_files', {
    ...options,
    params,
  })
}

export function upload(
  params: { 
    files: File[]; 
    strategy?: string; 
    folder_id?: number; 
    embed_provider?: string;
    embed_model?: string;
    embed_api_key?: string;
    embed_base_url?: string;
  },
  options?: AxiosRequestConfig,
) {
  const form = new FormData()
  params.files.forEach((file) => {
    form.append('files', file)
  })
  return request.post<API.Result<{ file_id: string }>>(`/upload_files`, form, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    ...options,
    params: {
      strategy: params.strategy,
      folder_id: params.folder_id,
      embed_provider: params.embed_provider,
      embed_model: params.embed_model,
      embed_api_key: params.embed_api_key,
      embed_base_url: params.embed_base_url,
    },
  })
}

export function remove(
  params: { file_name: string },
  options?: AxiosRequestConfig,
) {
  const { file_name, ..._params } = params
  return request.delete(`/delete_file/${encodeURIComponent(file_name)}`, {
    ...options,
    params: _params,
  })
}

export function getChunks(
  params: { file_name: string; session_id?: string },
  options?: AxiosRequestConfig,
) {
  return request.get<{
    status: string
    chunks: { id: string; content: string; docnm: string }[]
    total: number
  }>('/get_chunks', {
    ...options,
    params,
  })
}
