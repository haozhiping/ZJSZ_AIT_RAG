import iconNewchat from '@/assets/layout/newchat.svg'
import iconRepository from '@/assets/layout/repository.svg'
import logo from '@/assets/logo.png'
import { configState } from '@/store/config'
import { deviceState } from '@/store/device'
import { LineChartOutlined, DashboardOutlined } from '@ant-design/icons'
import { useNavigate } from 'react-router-dom'
import { useSnapshot } from 'valtio'
import { Background } from './background'
import { Footer } from './footer'
import './index.scss'
import { Nav } from './nav'
import { LogViewer } from '@/components/log-viewer'

const TITLE = import.meta.env.VITE_TITLE

export function BaseLayout({ children }: { children?: React.ReactNode }) {
  const navigate = useNavigate()
  const device = useSnapshot(deviceState)
  const config = useSnapshot(configState)

  return (
    <div className="base-layout">
      <div className="base-layout__sidebar">
        <div className="base-layout__logo">
          <img
            className="logo"
            src={logo}
            onClick={() => (device.chatting ? null : navigate('/'))}
          />
          <span className="title">{TITLE}</span>
        </div>

        <div className="base-layout__sidebar-main scrollbar-style">
          <div className="base-layout__sidebar-main-content">
            <div
              className="base-layout__nav-header"
              onClick={() => (device.chatting ? null : navigate('/'))}
            >
              <img className="base-layout__nav-header-icon" src={iconNewchat} />
              <span className="base-layout__nav-header-title">新对话</span>
            </div>

            <Nav />

            {config.displayEvaluationCenter && (
              <div
                className="base-layout__nav-header"
                onClick={() => (device.chatting ? null : navigate('/evaluation'))}
              >
                <LineChartOutlined className="base-layout__nav-header-icon" />
                <span className="base-layout__nav-header-title">评估中心</span>
              </div>
            )}

            {config.displaySystemMonitor && (
              <div
                className="base-layout__nav-header"
                onClick={() => (device.chatting ? null : navigate('/monitor'))}
              >
                <DashboardOutlined className="base-layout__nav-header-icon" />
                <span className="base-layout__nav-header-title">系统监控</span>
              </div>
            )}

            <div
              className="base-layout__nav-header"
              onClick={() => (device.chatting ? null : navigate('/repository'))}
            >
              <img
                className="base-layout__nav-header-icon"
                src={iconRepository}
              />
              <span className="base-layout__nav-header-title">知识库</span>
            </div>
          </div>

          <Footer />
        </div>
      </div>

      <div className="base-layout__content">{children}</div>

      <Background />

      {/* 实时后台日志 */}
      <LogViewer />
    </div>
  )
}
