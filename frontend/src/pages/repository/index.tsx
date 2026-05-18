import * as api from '@/api'
import IconDelete from '@/assets/repository/action/delete.svg'
import IconSearch from '@/assets/repository/search.svg'
import { PlusOutlined } from '@ant-design/icons'
import { useRequest } from 'ahooks'
import { Button, Checkbox, Input, Modal, Popconfirm, Space, Table, Tooltip } from 'antd'
import { configActions, configState } from '@/store/config'
import { useSnapshot } from 'valtio'
import { ColumnsType } from 'antd/es/table'
import { TableRowSelection } from 'antd/es/table/interface'
import dayjs from 'dayjs'
import { useMemo, useRef, useState } from 'react'
import { FileIcon } from './components/file-icon'
import RepositoryUpload, { RepositoryUploadRef } from './components/upload'
import styles from './index.module.scss'

type IRepository = API.Repository & {
  id: number
  $suffix: FileIcon
  number: number
  method: string
  enable: boolean
  status: string
}

export default function Index() {
  const { selectedKnowledgeBaseIds } = useSnapshot(configState)
  const [selectedFolderId, setSelectedFolderId] = useState<number | undefined>(undefined)

  const { data: folderData, refresh: refreshFolders } = useRequest(async () => {
    const { data } = await api.folder.list()
    return data.folders
  })

  const { data, refresh } = useRequest(
    async () => {
      const { data } = await api.repository.list({ folder_id: selectedFolderId }, { loading: false })
      return data?.map(
        (item, index) =>
          ({
            ...item,
            $suffix: item.file_name.split('.').pop() as FileIcon,
            id: index + 1,
            number: item.slice_count || 0,
            method: 'General',
            enable: true,
            status: item.status || 'success',
            error_msg: item.error_msg,
          }) satisfies IRepository,
      )
    },
    {
      refreshDeps: [selectedFolderId],
    },
  )

  // 智能轮询效果：检测到有正在处理的文件时自动刷新数据
  const [isPolling, setIsPolling] = useState(false)
  const timerRef = useRef<NodeJS.Timeout | null>(null)

  const stopPolling = () => {
    if (timerRef.current) {
      clearInterval(timerRef.current)
      timerRef.current = null
    }
    setIsPolling(false)
  }

  const startPolling = () => {
    if (timerRef.current) return
    setIsPolling(true)
    timerRef.current = setInterval(() => {
      refresh()
    }, 3000)
  }

  useMemo(() => {
    const hasProcessing = data?.some(item => item.status === 'processing')
    if (hasProcessing) {
      startPolling()
    } else {
      stopPolling()
    }
    return () => stopPolling()
  }, [data])

  const columns = useMemo<ColumnsType<IRepository>>(
    // ... no changes to columns ...
    () => [
      {
        title: '文件名',
        dataIndex: 'file_name',
        width: 200,
        render(value, row) {
          const displayValue = value.length > 10 ? value.substring(0, 10) + '...' : value;
          return (
            <div className={styles['repository-page__file-name']} title={value}>
              <FileIcon className={styles['icon']} suffix={row.$suffix} />
              <Button
                type="link"
                style={{ padding: 0, height: 'auto', color: 'inherit' }}
                onClick={() => handlePreview(row.file_name)}
              >
                {displayValue}
              </Button>
            </div>
          )
        },
      },
      {
        title: '切片数量',
        dataIndex: 'number',
        width: 100,
      },
      {
        title: '更新时间',
        dataIndex: 'updated_at',
        width: 200,
        render(value) {
          return dayjs(value).format('MM/DD/YYYY HH:mm:ss')
        },
      },
      {
        title: '切片方式',
        dataIndex: 'method',
        width: 100,
      },
      {
        title: '状态',
        dataIndex: 'status',
        width: 100,
        render(value, row) {
          if (value === 'processing') {
            return <div style={{ color: '#1890ff', fontSize: 12 }}>⏳ 解析中...</div>
          }
          if (value === 'failed') {
            return (
              <Tooltip title={row.error_msg || "未知错误"}>
                <div style={{ color: '#ff4d4f', fontSize: 12 }}>❌ 解析失败</div>
              </Tooltip>
            )
          }
          return <div style={{ color: '#52c41a', fontSize: 12, border: '1px solid #b7eb8f', padding: '2px 8px', borderRadius: '4px', display: 'inline-block', background: '#f6ffed' }}>已完成</div>
        },
      },
      {
        title: '操作',
        dataIndex: 'action',
        width: 120,
        render(_, row) {
          return (
            <Space>
              {row.status === 'processing' && (
                <Button
                  type="link"
                  size="small"
                  onClick={() => window.dispatchEvent(new Event('openLogViewer'))}
                >
                  查看日志
                </Button>
              )}
              <Popconfirm
                title="确定要删除该文件吗？"
                onConfirm={async () => {
                  await api.repository.remove({ file_name: row.file_name })
                  refresh()
                }}
              >
                <Button
                  color="default"
                  variant="text"
                  shape="circle"
                  size="small"
                >
                  <img src={IconDelete} />
                </Button>
              </Popconfirm>
            </Space>
          )
        },
      },
    ],
    [refresh],
  )
  const scroll = useMemo(() => {
    return {
      x: columns?.reduce((prev, current) => {
        return prev + parseInt(String(current.width ?? 0))
      }, 0),
    }
  }, [columns])

  // 搜索关键字
  const [searchKey, setSearchKey] = useState('')

  const [selectedRowKeys, setSelectedRowKeys] = useState<React.Key[]>([])

  const onSelectChange = (newSelectedRowKeys: React.Key[]) => {
    setSelectedRowKeys(newSelectedRowKeys)
  }
  const rowSelection: TableRowSelection<IRepository> = {
    selectedRowKeys,
    onChange: onSelectChange,
  }

  /* 上传 */
  const [openUpload, setOpenUpload] = useState(false)
  const uploadRef = useRef<RepositoryUploadRef>(null)
  const [uploading, setUploading] = useState(false)

  /* 预览 */
  const [previewOpen, setPreviewOpen] = useState(false)
  const [previewTitle, setPreviewTitle] = useState('')
  const [previewChunks, setPreviewChunks] = useState<any[]>([])
  const [previewLoading, setPreviewLoading] = useState(false)

  const handlePreview = async (fileName: string) => {
    setPreviewTitle(fileName)
    setPreviewOpen(true)
    setPreviewLoading(true)
    try {
      const { data: res } = await api.repository.getChunks({
        file_name: fileName,
        // session_id 不传则后端自动 fallback 到 user_id
      })
      setPreviewChunks(res.chunks || [])
    } catch (error) {
      window.$app.message.error('获取预览内容失败')
    } finally {
      setPreviewLoading(false)
    }
  }

  /* 新增文件夹 */
  const [folderModalOpen, setFolderModalOpen] = useState(false)
  const [newFolderName, setNewFolderName] = useState('')

  const handleCreateFolder = async () => {
    if (!newFolderName.trim()) return
    await api.folder.create({ name: newFolderName })
    setNewFolderName('')
    setFolderModalOpen(false)
    refreshFolders()
    window.$app.message.success('创建文件夹成功')
  }

  const handleDeleteFolder = async (id: number) => {
    await api.folder.remove(id)
    if (selectedFolderId === id) setSelectedFolderId(undefined)
    refreshFolders()
    window.$app.message.success('删除文件夹成功')
  }

  return (
    <div className={styles['repository-page']}>
      <div className={styles['repository-page__header']}>
        <div className={styles['title']}>知识库 (Knowledge Base)</div>
        <div className={styles['desc']}>
          分类管理文档并等待解析完成，以获得最佳对话体验。
        </div>
      </div>

      <div className={styles['repository-page__content']}>
        {/* 左侧文件夹侧边栏 */}
        <div className={styles['folder-sidebar']}>
          <div className={styles['folder-sidebar__header']}>
            <span>知识库目录</span>
            <Button
              type="text"
              size="small"
              icon={<PlusOutlined />}
              onClick={() => setFolderModalOpen(true)}
            />
          </div>
          <div className={styles['folder-sidebar__list']}>
            <div
              className={`${styles['folder-item']} ${selectedFolderId === undefined ? styles['active'] : ''
                }`}
              onClick={() => setSelectedFolderId(undefined)}
            >
              <div style={{ display: 'flex', alignItems: 'center', width: '100%' }}>
                <Checkbox
                  checked={selectedKnowledgeBaseIds.length === 0}
                  onChange={(e) => {
                    e.stopPropagation()
                    if (e.target.checked) configActions.setSelectedKnowledgeBaseIds([])
                  }}
                  style={{ marginRight: 8 }}
                />
                <span className={styles['name']}>全部文档 (All)</span>
              </div>
            </div>
            {folderData?.map((folder) => {
              const folderKey = String(folder.id);
              const isChecked = selectedKnowledgeBaseIds.includes(folderKey);
              return (
                <div
                  key={folder.id}
                  className={`${styles['folder-item']} ${selectedFolderId === folder.id ? styles['active'] : ''
                    }`}
                  onClick={() => setSelectedFolderId(folder.id)}
                >
                  <Checkbox
                    checked={isChecked}
                    onChange={(e) => {
                      e.stopPropagation()
                      let nextIds = [...selectedKnowledgeBaseIds]
                      if (e.target.checked) {
                        nextIds.push(folderKey)
                      } else {
                        nextIds = nextIds.filter(id => id !== folderKey)
                      }
                      configActions.setSelectedKnowledgeBaseIds(nextIds)
                    }}
                    style={{ marginRight: 8 }}
                  />
                  <span className={styles['name']}>{folder.name}</span>
                  <Popconfirm
                    title="确定要删除该文件夹及其包含的所有文件吗？此操作不可恢复。"
                    onConfirm={(e) => {
                      e?.stopPropagation()
                      handleDeleteFolder(folder.id)
                    }}
                  >
                    <Button
                      type="text"
                      size="small"
                      className={styles['delete-btn']}
                      icon={<img src={IconDelete} style={{ width: 12 }} />}
                      onClick={(e) => e.stopPropagation()}
                    />
                  </Popconfirm>
                </div>
              )
            })}
          </div>
        </div>

        {/* 右侧文件列表 */}
        <div className={styles['repository-page__body']}>
          <div className={styles['header']}>
            <Input
              placeholder="搜索当前目录文件"
              prefix={<img src={IconSearch} />}
              style={{ width: 210 }}
              value={searchKey}
              onChange={(e) => setSearchKey(e.target.value)}
            />

            <Button type="primary" onClick={() => setOpenUpload(true)}>
              <PlusOutlined />
              添加文档
            </Button>
          </div>

          <Table<IRepository>
            rowKey="id"
            columns={columns}
            dataSource={data?.filter(item =>
              item.file_name.toLowerCase().includes(searchKey.toLowerCase())
            )}
            rowSelection={rowSelection}
            scroll={scroll}
            pagination={false}
            locale={{
              emptyText: (
                <div style={{ padding: '20px', color: '#999' }}>
                  当前目录为空，请点击右上方“添加文档”上传文件。
                </div>
              )
            }}
          />
        </div>
      </div>

      <Modal
        title="创建新文件夹"
        open={folderModalOpen}
        onCancel={() => setFolderModalOpen(false)}
        onOk={handleCreateFolder}
      >
        <Input
          placeholder="请输入文件夹名称"
          value={newFolderName}
          onChange={(e) => setNewFolderName(e.target.value)}
        />
      </Modal>

      <Modal
        title={previewTitle}
        open={previewOpen}
        onCancel={() => setPreviewOpen(false)}
        footer={null}
        width={800}
      >
        <div style={{ maxHeight: 600, overflowY: 'auto' }}>
          {previewLoading ? (
            <div style={{ textAlign: 'center', padding: 20 }}>加载中...</div>
          ) : (
            previewChunks.map((chunk, idx) => (
              <div
                key={idx}
                style={{
                  padding: '12px',
                  borderBottom: '1px solid #f0f0f0',
                  background: idx % 2 === 0 ? '#fafafa' : '#fff',
                }}
              >
                <div
                  style={{ color: '#999', fontSize: '12px', marginBottom: '4px' }}
                >
                  切片 #{idx + 1}
                </div>
                <div style={{ whiteSpace: 'pre-wrap' }}>{chunk.content}</div>
              </div>
            ))
          )}
        </div>
      </Modal>

      <Modal
        title="上传文档"
        open={openUpload}
        width={400}
        destroyOnClose
        onCancel={() => {
          if (uploading) return
          setOpenUpload(false)
        }}
        onOk={async () => {
          setUploading(true)
          try {
            await uploadRef.current?.submit()
            setOpenUpload(false)
            refresh()
          } finally {
            setUploading(false)
          }
        }}
      >
        <RepositoryUpload
          folderId={selectedFolderId}
          folders={folderData || []}
          beforeUpload={() => false}
          ref={uploadRef}
        />
      </Modal>
    </div>
  )
}
