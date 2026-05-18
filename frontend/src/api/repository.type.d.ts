declare namespace API {
  type Folder = {
    id: number
    name: string
    user_id: string
    created_at: string
    updated_at: string
  }

  type Repository = {
    created_at: string
    file_name: string
    updated_at: string
    user_id: string
    slice_count: number
    folder_id: number | null
    status: string
    error_msg?: string
}
