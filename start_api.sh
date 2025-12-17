#!/bin/bash
# 启动API服务器脚本

echo "启动Flask API服务器..."
echo "确保已安装依赖: pip install -r requirements_api.txt"
echo ""

cd "$(dirname "$0")"
python3 api_server.py




