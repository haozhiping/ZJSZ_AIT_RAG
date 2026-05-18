import ComPageLayout from '@/components/page-layout';
import { Card, Col, Row, Statistic, Tag, Progress, Badge, Space, Typography, Spin } from 'antd';
import { 
  DashboardOutlined, 
  DatabaseOutlined, 
  CheckCircleOutlined, 
  SyncOutlined, 
  CloseCircleOutlined,
  CloudServerOutlined,
  BlockOutlined
} from '@ant-design/icons';
import { useRequest } from 'ahooks';
import * as api from '@/api';
import { useState } from 'react';

const { Title, Text, Paragraph } = Typography;

export default function MonitorPage() {
  const [hasLoaded, setHasLoaded] = useState(false);
  const { data: stats, loading, refresh } = useRequest(async () => {
    const res = await api.monitor.getStats();
    return res.data.data;
  }, {
    pollingInterval: 5000, // 每5秒轮询一次
    onSuccess: (data) => {
      if (data) setHasLoaded(true);
    }
  });

  if (!hasLoaded && !stats) {
    return (
      <ComPageLayout>
        <div style={{ padding: '100px', textAlign: 'center' }}>
          <Spin size="large" tip="正在初始化监控服务..." />
        </div>
      </ComPageLayout>
    );
  }

  const taskStats = stats?.tasks || { success: 0, processing: 0, failed: 0, total_slices: 0 };
  const services = stats?.services || { database: 'unknown', elasticsearch: 'unknown' };
  const config = stats?.config || {};

  return (
    <ComPageLayout>
      <div style={{ padding: '24px' }}>
        <div style={{ marginBottom: '24px' }}>
          <Title level={2} style={{ margin: 0, display: 'flex', alignItems: 'center' }}>
            <DashboardOutlined style={{ marginRight: 12 }} />
            系统运行监控 (System Monitor)
          </Title>
          <Text type="secondary">实时监控后端服务状态及文档解析任务负载</Text>
        </div>

        <Row gutter={[16, 16]}>
          {/* 第一排：核心任务指标 */}
          <Col span={6}>
            <Card bordered={false} hoverable>
              <Statistic
                title="已解析切片总量"
                value={taskStats.total_slices}
                prefix={<BlockOutlined />}
                valueStyle={{ color: '#1890ff' }}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card bordered={false} hoverable>
              <Statistic
                title="解析成功文件"
                value={taskStats.success}
                prefix={<CheckCircleOutlined style={{ color: '#52c41a' }} />}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card bordered={false} hoverable>
              <Statistic
                title="正在解析"
                value={taskStats.processing}
                prefix={<SyncOutlined spin style={{ color: '#faad14' }} />}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card bordered={false} hoverable>
              <Statistic
                title="解析失败"
                value={taskStats.failed}
                prefix={<CloseCircleOutlined style={{ color: '#ff4d4f' }} />}
              />
            </Card>
          </Col>

          {/* 第二排：服务健康状态 */}
          <Col span={12}>
            <Card title="基础设施状态 (Infrastructure)" bordered={false} style={{ height: '100%' }}>
              <Space direction="vertical" size="large" style={{ width: '100%' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <Space><DatabaseOutlined /> <Text strong>PostgreSQL 数据库</Text></Space>
                  <Badge status={services.database === 'healthy' ? 'processing' : 'error'} 
                         text={<Tag color={services.database === 'healthy' ? 'success' : 'error'}>{services.database.toUpperCase()}</Tag>} />
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <Space><BlockOutlined /> <Text strong>Elasticsearch 引擎</Text></Space>
                  <Space>
                    {services.es_info?.version && <Text type="secondary">v{services.es_info.version}</Text>}
                    <Badge status={services.elasticsearch === 'healthy' ? 'processing' : 'error'} 
                           text={<Tag color={services.elasticsearch === 'healthy' ? 'success' : 'error'}>{services.elasticsearch.toUpperCase()}</Tag>} />
                  </Space>
                </div>
              </Space>
            </Card>
          </Col>

          <Col span={12}>
            <Card title="当前模型配置 (Model Config)" bordered={false} style={{ height: '100%' }}>
              <Space direction="vertical" size="small" style={{ width: '100%' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <Text type="secondary">推理服务商 (LLM):</Text>
                  <Tag color="blue">{config.llm_provider}</Tag>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <Text type="secondary">向量服务商 (Embedding):</Text>
                  <Tag color="cyan">{config.embedding_provider}</Tag>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <Text type="secondary">当前向量模型:</Text>
                  <Text code>{config.embedding_model}</Text>
                </div>
              </Space>
            </Card>
          </Col>

          {/* 第三排：解析成功率视图 */}
          <Col span={24}>
            <Card title="解析质量概览" bordered={false}>
              <Row align="middle">
                <Col span={4}>
                  <Progress type="circle" percent={Math.round((taskStats.success / (taskStats.success + taskStats.failed || 1)) * 100)} 
                            strokeColor={{ '0%': '#108ee9', '100%': '#87d068' }} />
                </Col>
                <Col span={20}>
                  <div style={{ paddingLeft: '40px' }}>
                    <Title level={4}>文档处理健康度分析</Title>
                    <Paragraph>
                      当前系统运行在 <Text strong>{config.embedding_provider}</Text> 架构下。
                      成功解析切片数已达到 <Text type="success" strong>{taskStats.total_slices}</Text> 条。
                      {taskStats.failed > 0 && <Text type="danger"> 发现有 {taskStats.failed} 个文件解析中断，请检查模型连接或文件格式。</Text>}
                    </Paragraph>
                  </div>
                </Col>
              </Row>
            </Card>
          </Col>
        </Row>
      </div>
    </ComPageLayout>
  );
}
