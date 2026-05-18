import { request } from './request'

export function list() {
  return request.get<{
    folders: API.Folder[]
  }>('/folders')
}

export function create(params: { name: string }) {
  return request.post<API.Folder>('/folders', params)
}

export function update(id: number, params: { name: string }) {
  return request.put<API.Folder>(`/folders/${id}`, params)
}

export function remove(id: number) {
  return request.delete<void>(`/folders/${id}`)
}
