#!/bin/bash

echo "=== 应用启动脚本 ==="

# 等待数据库就绪
echo "等待数据库连接..."
python -c "
import time
import os
import psycopg2
from psycopg2 import OperationalError

max_retries = 30
retry_count = 0

while retry_count < max_retries:
    try:
        conn = psycopg2.connect(os.environ['DATABASE_URL'])
        conn.close()
        print('数据库连接成功!')
        break
    except OperationalError:
        retry_count += 1
        print(f'等待数据库... ({retry_count}/{max_retries})')
        time.sleep(2)
else:
    print('数据库连接失败!')
    exit(1)
"

# 检查并运行数据库迁移
echo "检查数据库迁移状态..."
python3 <<EOF
import os
from alembic.config import Config
from alembic import command
from sqlalchemy import create_engine, inspect

database_url = os.getenv('DATABASE_URL', 'postgresql://postgres:pg123456@gsk_pg:5432/gsk')
engine = create_engine(database_url)
inspector = inspect(engine)

try:
    # 检查 alembic_version 表是否存在
    table_exists = inspector.has_table('alembic_version')
    print(f'alembic_version 表是否存在: {table_exists}')
    
    alembic_cfg = Config('alembic.ini')
    
    if not table_exists:
        print('首次部署，初始化包含所有表，标记为最新版本 (head)...')
        command.stamp(alembic_cfg, 'head')
        print('标记完成')
    
    print('正在运行数据库向后迁移到最新版本 (head)...')
    command.upgrade(alembic_cfg, 'head')
    print('数据库迁移完成')
except Exception as e:
    print(f'迁移过程出错: {type(e).__name__}: {e}')
    print('警告: 迁移失败，但应用将继续尝试启动')
EOF

echo "启动应用服务..."
exec "$@"