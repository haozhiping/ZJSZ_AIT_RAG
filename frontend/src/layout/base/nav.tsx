import * as api from '@/api'
import { sessionActions, sessionState } from '@/store/session'
import { DeleteOutlined } from '@ant-design/icons'
import { useRequest } from 'ahooks'
import { Collapse, Modal, message } from 'antd'
import dayjs from 'dayjs'
import { useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import { useSnapshot } from 'valtio'
import './nav.scss'

export function Nav() {
  const navigate = useNavigate()

  const session = useSnapshot(sessionState)

  useRequest(
    async () => {
      const { data } = await api.session.list(
        {},
        {
          loading: session.list.length ? false : true,
        },
      )
      return data
    },
    {
      refreshDeps: [session.updateKey],
      onSuccess(data) {
        sessionActions.setList(data?.sessions || [])
      },
    },
  )

  const handleDelete = (e: React.MouseEvent, sessionId: string) => {
    e.stopPropagation()
    Modal.confirm({
      title: '删除会话',
      content: '确认要删除该会话及其所有聊天记录吗？此操作不可撤销。',
      okText: '确认',
      cancelText: '取消',
      okButtonProps: { danger: true },
      onOk: async () => {
        try {
          await api.session.remove({ session_id: sessionId })
          message.success('会话已删除')
          sessionActions.updateKey()
          // 如果当前正在该会话中，则回到首页
          if (window.location.pathname.includes(sessionId)) {
            navigate('/')
          }
        } catch (error: any) {
          message.error('删除失败')
        }
      },
    })
  }

  const items = useMemo(
    () => [
      {
        key: '1',
        label: '历史',
        children: (
          <div className="base-layout-nav__list">
            {session.list?.map((item) => (
              <div
                className="base-layout-nav__item"
                key={item.session_id}
                onClick={() => navigate(`/chat/${item.session_id}`)}
              >
                <div className="base-layout-nav__item-content">
                  <div className="time">
                    {dayjs(item.created_at).format('HH:mm YYYY/MM/DD')}
                  </div>
                  <div className="title">{item.session_name}</div>
                </div>
                <DeleteOutlined
                  className="delete-icon"
                  onClick={(e) => handleDelete(e, item.session_id)}
                />
              </div>
            ))}
          </div>
        ),
      },
    ],
    [session.list],
  )

  return (
    <div className="base-layout-nav">
      <Collapse items={items} accordion />
    </div>
  )
}
