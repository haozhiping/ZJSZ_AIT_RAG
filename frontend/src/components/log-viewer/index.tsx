import {
  CaretDownOutlined,
  CaretUpOutlined,
  ConsoleSqlOutlined,
  DeleteOutlined,
  ExportOutlined,
} from '@ant-design/icons'
import { Button, Space, Tooltip } from 'antd'
import { useEffect, useRef, useState } from 'react'
import './index.scss'

export function LogViewer() {
  const [logs, setLogs] = useState<string[]>([])
  const [isCollapsed, setIsCollapsed] = useState(true)
  const scrollRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    // 优先使用环境变量，如果没有则根据当前浏览器地址自适应
    let apiBase = import.meta.env.VITE_API_BASE || ''
    if (!apiBase || apiBase.startsWith('/')) {
      // 如果是相对路径或为空，拼上当前域名
      apiBase = `${window.location.origin}${apiBase}`
    }

    // 如果是开发环境且访问的是 5173，尝试自动转向 8001
    if (apiBase.includes(':5173')) {
      apiBase = apiBase.replace(':5173', ':8001')
    }

    const eventSource = new EventSource(`${apiBase}/stream_logs`)

    eventSource.onmessage = (event) => {
      setLogs((prev) => {
        const next = [...prev, event.data]
        // 限制日志条数，防止内存溢出
        return next.slice(-200)
      })
    }

    eventSource.onerror = (err) => {
      console.error('SSE Error:', err)
      eventSource.close()
    }

    const handleOpenLogViewer = () => setIsCollapsed(false)
    window.addEventListener('openLogViewer', handleOpenLogViewer)

    return () => {
      eventSource.close()
      window.removeEventListener('openLogViewer', handleOpenLogViewer)
    }
  }, [])

  useEffect(() => {
    if (!isCollapsed && scrollRef.current) {
      // 延迟微秒确保 DOM 已更新
      setTimeout(() => {
        if (scrollRef.current) {
          scrollRef.current.scrollTop = scrollRef.current.scrollHeight
        }
      }, 50)
    }
  }, [logs, isCollapsed])

  // 独立窗口打开日志
  const openInNewWindow = (e: React.MouseEvent) => {
    e.stopPropagation()
    // 获取当前 API 地址
    let apiBase = import.meta.env.VITE_API_BASE || ''
    if (!apiBase || apiBase.startsWith('/')) {
      apiBase = `${window.location.origin}${apiBase}`
    }
    if (apiBase.includes(':5173')) {
      apiBase = apiBase.replace(':5173', ':8001')
    }
    // 跳转到后端的实时日志流页面
    window.open(`${apiBase}/stream_logs`, '_blank')
  }

  if (isCollapsed) {
    return (
      <div 
        className="log-viewer collapsed" 
        onClick={() => setIsCollapsed(false)}
        title="查看后台日志"
      >
        <div className="log-viewer__bubble">
          <ConsoleSqlOutlined />
        </div>
      </div>
    )
  }

  return (
    <div className="log-viewer expanded">
      <div className="log-viewer__panel">
        <div className="log-viewer__header" onClick={() => setIsCollapsed(true)}>
          <Space>
            <ConsoleSqlOutlined />
            <span className="title">后台实时日志 (Real-time Logs)</span>
          </Space>
          <Space size={4}>
            <Tooltip title="独立窗口查看 (全屏推送)">
              <Button
                type="text"
                size="small"
                icon={<ExportOutlined />}
                onClick={openInNewWindow}
                style={{ color: '#aaa' }}
              />
            </Tooltip>
            <Tooltip title="清除日志">
              <Button
                type="text"
                size="small"
                icon={<DeleteOutlined />}
                onClick={(e) => {
                  e.stopPropagation()
                  setLogs([])
                }}
                style={{ color: '#aaa' }}
              />
            </Tooltip>
            <CaretDownOutlined style={{ color: '#aaa', marginLeft: 4 }} />
          </Space>
        </div>

        <div className="log-viewer__content scrollbar-style" ref={scrollRef}>
          {logs.length === 0 ? (
            <div className="empty-tip">暂无日志数据，等待系统操作...</div>
          ) : (
            <>
              {logs.map((log, index) => (
                <div key={index} className="log-line">
                  <span className="log-index">[{index + 1}]</span>
                  <span className="log-text">{log}</span>
                </div>
              ))}
              <div style={{ height: 20 }} />
            </>
          )}
        </div>
      </div>
    </div>
  )
}
