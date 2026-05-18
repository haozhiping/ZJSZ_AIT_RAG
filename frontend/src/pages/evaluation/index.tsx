import ComPageLayout from '@/components/page-layout';
import { Card, Col, Row, Statistic, Typography, Spin, Table, Tag, Empty } from 'antd';
import { LineChartOutlined, AuditOutlined, DatabaseOutlined, AimOutlined } from '@ant-design/icons';
import { useRequest } from 'ahooks';
import * as api from '@/api';
import { useState } from 'react';

const { Title, Text, Paragraph } = Typography;

export default function EvaluationPage() {
  const [hasLoaded, setHasLoaded] = useState(false);
  const { data: stats, loading } = useRequest(async () => {
    const res = await api.monitor.getStats();
    return res.data.data;
  }, {
    pollingInterval: 10000, // 评估数据更新慢，10秒轮询即可
    onSuccess: (data) => {
      if (data) setHasLoaded(true);
    }
  });

  if (!hasLoaded && !stats) {
    return (
      <ComPageLayout>
        <div style={{ padding: '100px', textAlign: 'center' }}>
          <Spin size="large" tip="正在审计对话轨迹..." />
        </div>
      </ComPageLayout>
    );
  }

  const evalData = stats?.evaluation || { avg_similarity: 0, max_similarity: 0, trace_count: 0 };

  return (
    <ComPageLayout>
      <div style={{ padding: '24px' }}>
        <div style={{ marginBottom: '24px' }}>
          <Title level={2} style={{ margin: 0, display: 'flex', alignItems: 'center' }}>
            <LineChartOutlined style={{ marginRight: 12 }} />
            评估中心 (Evaluation Center)
          </Title>
          <Text type="secondary">基于 RAG 系统检索轨迹的自动化质量审计与审计</Text>
        </div>

        <Row gutter={[16, 16]}>
          {/* 核心质量指标 */}
          <Col span={8}>
            <Card bordered={false} hoverable>
              <Statistic
                title="平均检索相似度 (Loyalty)"
                value={evalData.avg_similarity * 100}
                precision={2}
                suffix="%"
                prefix={<AimOutlined style={{ color: '#1890ff' }} />}
                help="反映检索出的知识切片与问题的语义契合度"
              />
            </Card>
          </Col>
          <Col span={8}>
            <Card bordered={false} hoverable>
              <Statistic
                title="最高引用得分 (Relevance)"
                value={evalData.max_similarity * 100}
                precision={2}
                suffix="%"
                prefix={<AuditOutlined style={{ color: '#52c41a' }} />}
              />
            </Card>
          </Col>
          <Col span={8}>
            <Card bordered={false} hoverable>
              <Statistic
                title="已审计踪迹 (Traces)"
                value={evalData.trace_count}
                prefix={<DatabaseOutlined style={{ color: '#faad14' }} />}
              />
            </Card>
          </Col>

          {/* 详细审计说明 */}
          <Col span={24}>
            <Card title="自动化审计说明" bordered={false}>
              <Typography>
                <Title level={4}>质量评估体系已上线</Title>
                <Paragraph>
                  目前评估中心已对接后端 <Text code>messages</Text> 审计链。每当用户进行提问时，系统会自动记录检索片段的 <Text strong>Elasticsearch BM25/Vector Score</Text>。
                </Paragraph>
                <Paragraph>
                  <ul>
                    <li>
                      <Text strong>忠实度 (Faithfulness)</Text>: 
                      当前系统审计显示平均分值为 <Tag color={evalData.avg_similarity > 0.5 ? 'success' : 'warning'}>{(evalData.avg_similarity * 100).toFixed(2)}%</Tag>。
                      这意味着生成的回答有较高概率完全基于本地知识库。
                    </li>
                    <li>
                      <Text strong>溯源可用性</Text>: 
                      目前系统已完成对 <Text strong>{evalData.trace_count}</Text> 条历史对话的追随分析。
                    </li>
                  </ul>
                </Paragraph>
                {evalData.trace_count === 0 && (
                  <Empty description="暂无审计数据，请先在聊天窗口进行对话测试" />
                )}
              </Typography>
            </Card>
          </Col>
        </Row>
      </div>
    </ComPageLayout>
  );
}
