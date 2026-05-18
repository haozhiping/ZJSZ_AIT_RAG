import footerBg from '@/assets/layout/footer-bg.svg'
import { configActions, configState } from '@/store/config'
import { userState, userActions } from '@/store/user'
import { SettingOutlined, QuestionCircleOutlined, LogoutOutlined } from '@ant-design/icons'
import { Avatar, Form, Modal, Select, Space, Switch, message, Input, Divider, Tooltip, Tabs, Button } from 'antd'
import { useState } from 'react'
import { useSnapshot } from 'valtio'
import { useNavigate } from 'react-router-dom'
import { logout } from '@/api/user'
import './footer.scss'

export function Footer() {
  const user = useSnapshot(userState)
  const config = useSnapshot(configState)
  const [isModalOpen, setIsModalOpen] = useState(false)
  const navigate = useNavigate()

  const handleLogout = async () => {
    try {
      await logout()
    } catch (e) {
      console.error(e)
    } finally {
      userActions.logout()
      navigate('/login')
      message.success('已退出登录')
    }
  }

  return (
    <div className="base-layout-footer">
      <img className="base-layout-footer__bg" src={footerBg} />
      <div className="base-layout-footer__main">
        <div className="header">
          <Avatar className="avatar" size="large">
            {user.username?.slice(0, 1).toUpperCase()}
          </Avatar>

          <Space className="icon-group">
            <Tooltip title="退出登录">
              <LogoutOutlined 
                className="edit"
                onClick={handleLogout}
              />
            </Tooltip>
            <SettingOutlined
              className="setting"
              onClick={() => setIsModalOpen(true)}
            />
          </Space>
        </div>

        <div className="body scrollbar-style">
          <div className="username">{user.username}</div>
        </div>

        <div className="footer"></div>
      </div>

      <Modal
        title="RAG 系统高级设置"
        open={isModalOpen}
        onCancel={() => setIsModalOpen(false)}
        width={750}
        destroyOnHidden
        bodyStyle={{ padding: '0 24px 24px' }}
        footer={[
          <Button key="back" onClick={() => setIsModalOpen(false)}>
            取消
          </Button>,
          <Button 
            key="submit" 
            type="primary" 
            onClick={() => {
              message.success('配置已成功保存并即时生效')
              setIsModalOpen(false)
            }}
          >
            保存配置
          </Button>,
        ]}
      >
        <Form layout="vertical">
          <Tabs defaultActiveKey="llm" items={[
            {
              key: 'llm',
              label: '模型与推理 (LLM)',
              children: (
                <div style={{ marginTop: 16 }}>
                  <Divider orientation="left" style={{ marginTop: 0 }}>核心对话模型 (LLM)</Divider>
                  <Form.Item 
                    label={
                      <Space>
                        模型提供商 (Provider)
                        <Tooltip title="选择底层的 LLM 提供商，Ollama 为本地运行">
                          <QuestionCircleOutlined style={{ color: '#999' }} />
                        </Tooltip>
                      </Space>
                    }
                  >
                    <Select
                      value={config.llmProvider}
                      onChange={(value) => configActions.setLlmProvider(value)}
                      options={[
                        { label: 'DashScope (通义千问/阿里云)', value: 'DASHSCOPE' },
                        { label: 'Ollama (本地模型)', value: 'OLLAMA' },
                        { label: 'OpenAI (官方 API)', value: 'OPENAI' },
                        { label: 'DeepSeek (原生 API)', value: 'DEEPSEEK' },
                        { label: 'vLLM (自定义部署)', value: 'VLLM' },
                      ]}
                    />
                  </Form.Item>

                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                    <Form.Item label="模型名称 (Model Name)">
                      <Input 
                        placeholder="例如 deepseek-r1" 
                        value={config.llmModel} 
                        onChange={(e) => configActions.setLlmModel(e.target.value)}
                      />
                    </Form.Item>
                    <Form.Item label="API Key">
                      <Input.Password 
                        placeholder="填写您的 API 密钥" 
                        value={config.llmApiKey} 
                        onChange={(e) => configActions.setLlmApiKey(e.target.value)}
                      />
                    </Form.Item>
                  </div>

                  <Form.Item label="接口地址 (Base URL)">
                    <Input 
                      placeholder="默认使用所选 Provider 的官方地址" 
                      value={config.llmBaseUrl} 
                      onChange={(e) => configActions.setLlmBaseUrl(e.target.value)}
                    />
                  </Form.Item>

                  <Divider orientation="left" style={{ marginTop: 24 }}>向量化模型配置 (Embedding)</Divider>
                  <Form.Item 
                    label={
                      <Space>
                        提供商 (Provider)
                        <Tooltip title="嵌入模型提供商，推荐与 LLM 保持一致或使用 Ollama">
                          <QuestionCircleOutlined style={{ color: '#999' }} />
                        </Tooltip>
                      </Space>
                    }
                  >
                    <Select
                      value={config.embedProvider}
                      onChange={(value) => configActions.setEmbedProvider(value)}
                      options={[
                        { label: 'DashScope (通义千问/阿里云)', value: 'DASHSCOPE' },
                        { label: 'Ollama (本地模型)', value: 'OLLAMA' },
                        { label: 'OpenAI (官方 API)', value: 'OPENAI' },
                      ]}
                    />
                  </Form.Item>

                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                    <Form.Item label="模型名称 (Model Name)">
                      <Input 
                        placeholder="例如 text-embedding-v3" 
                        value={config.embedModel} 
                        onChange={(e) => configActions.setEmbedModel(e.target.value)}
                      />
                    </Form.Item>
                    <Form.Item label="API Key">
                      <Input.Password 
                        placeholder="留空则默认使用上方 LLM Key" 
                        value={config.embedApiKey} 
                        onChange={(e) => configActions.setEmbedApiKey(e.target.value)}
                      />
                    </Form.Item>
                  </div>

                  <Form.Item label="接口地址 (Base URL)">
                    <Input 
                      placeholder="留空即使用默认地址" 
                      value={config.embedBaseUrl} 
                      onChange={(e) => configActions.setEmbedBaseUrl(e.target.value)}
                    />
                  </Form.Item>
                </div>
              )
            },
            {
              key: 'rag',
              label: '数据处理与检索 (RAG)',
              children: (
                <div style={{ marginTop: 16 }}>
                  <Form.Item label="文档切分策略 (Chunking Strategy)">
                    <Select
                      value={config.chunkingStrategy}
                      onChange={(value) => configActions.setChunkingStrategy(value)}
                      options={[
                        { label: '基础切分 (Naive)', value: 'naive' },
                        { label: '重叠切分 (Overlapping)', value: 'overlapping' },
                        { label: '语义切分 (Semantic)', value: 'semantic' },
                        { label: '视觉切分 (DeepDoc)', value: 'deepdoc' },
                      ]}
                    />
                  </Form.Item>

                  <Form.Item label="检索方式 (Retrieval Method)">
                    <Select
                      mode="multiple"
                      value={config.retrievalMethods as string[]}
                      onChange={(value) => configActions.setRetrievalMethods(value as any)}
                      options={[
                        { label: '向量检索 (Vector Semantic)', value: 'vector' },
                        { label: '全文检索 (Keyword/BM25)', value: 'keyword' },
                      ]}
                      placeholder="请选择检索方式"
                    />
                  </Form.Item>

                  <Form.Item label="高级优化开关">
                    <Space direction="vertical" style={{ width: '100%' }}>
                      {[
                        { label: '启用文件名强力增强 (Boost Filename)', key: 'enableBoostFilename', action: configActions.setEnableBoostFilename },
                        { label: '启用重排序 (Re-ranking)', key: 'enableRerank', action: configActions.setEnableRerank },
                        { label: '启用查询重写 (Query Expansion)', key: 'enableQueryExpansion', action: configActions.setEnableQueryExpansion },
                        { label: '启用智能推荐问题 (Recommended Questions)', key: 'enableRecommendedQuestions', action: configActions.setEnableRecommendedQuestions },
                        { label: '启用问题深度联想 (Advanced Association)', key: 'enableCitation', action: (val: boolean) => (configActions as any).setEnableCitation?.(val) },
                        { label: '启用实时网页搜索 (Web Search)', key: 'enableWebSearch', action: (val: boolean) => (configActions as any).setEnableWebSearch?.(val) },
                        { label: '启用上下文压缩 (Context Compression)', key: 'enableContextCompression', action: configActions.setEnableContextCompression },
                        { label: '启用异步文档解析 (Async Parsing)', key: 'enableAsyncParsing', action: configActions.setEnableAsyncParsing },
                        { label: '启用语义缓存 (Semantic Cache)', key: 'enableSemanticCache', action: configActions.setEnableSemanticCache },
                        { label: '启用引用高亮预览 (PDF Highlight)', key: 'enableHighlight', action: configActions.setEnableHighlight },
                      ].map((item) => (
                        <div
                          key={item.key}
                          style={{
                            display: 'flex',
                            justifyContent: 'space-between',
                            alignItems: 'center',
                          }}
                        >
                          <span>{item.label}</span>
                          <Switch
                            checked={(config as any)[item.key]}
                            onChange={(val) => item.action(val)}
                          />
                        </div>
                      ))}
                    </Space>
                  </Form.Item>
                </div>
              )
            },
            {
              key: 'modules',
              label: '实战插件 (Advanced)',
              children: (
                <div style={{ marginTop: 16 }}>
                  <Form.Item>
                    <Space direction="vertical" style={{ width: '100%' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <Space>
                          <span>评估中心 (Evaluation Center)</span>
                          <Tooltip title="基于 RAGAS 的自动化质量审计模块">
                            <QuestionCircleOutlined style={{ color: '#999' }} />
                          </Tooltip>
                        </Space>
                        <Switch
                          checked={config.displayEvaluationCenter}
                          onChange={(val) => configActions.setDisplayEvaluationCenter(val)}
                        />
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <Space>
                          <span>性能监控 (System Monitor)</span>
                          <Tooltip title="基于 Prometheus 的实时延迟与负载看板">
                            <QuestionCircleOutlined style={{ color: '#999' }} />
                          </Tooltip>
                        </Space>
                        <Switch
                          checked={config.displaySystemMonitor}
                          onChange={(val) => configActions.setDisplaySystemMonitor(val)}
                        />
                      </div>
                    </Space>
                  </Form.Item>
                </div>
              )
            }
          ]} />
        </Form>
      </Modal>
    </div>
  )
}
