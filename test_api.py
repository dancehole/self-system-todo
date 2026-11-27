import urllib.request
import json

print("=== 测试API接口 ===")

# 测试根路径
print("\n1. 测试根路径 /api/todo/")
r = urllib.request.urlopen('http://localhost:8000/api/todo/')
data = json.loads(r.read())
print(json.dumps(data, indent=2, ensure_ascii=False))

# 测试今日任务
print("\n2. 测试今日任务 /api/todo/tasks/today")
r = urllib.request.urlopen('http://localhost:8000/api/todo/tasks/today')
data = json.loads(r.read())
print(f"任务数量: {len(data)}")
for task in data:
    print(f"  - {task['title']} ({task['status']})")

# 测试创建任务
print("\n3. 测试创建任务 POST /api/todo/tasks/")
task_data = {
    "title": "前后端联调测试任务",
    "content": "这是一个**测试任务**，用来验证前后端联调是否正常工作",
    "priority": "P2",
    "workload_type": "短期任务",
    "status": "未开始"
}
req = urllib.request.Request(
    'http://localhost:8000/api/todo/tasks/',
    data=json.dumps(task_data).encode('utf-8'),
    headers={'Content-Type': 'application/json'},
    method='POST'
)
r = urllib.request.urlopen(req)
new_task = json.loads(r.read())
print(f"创建成功! ID: {new_task['id']}, 标题: {new_task['title']}")

# 测试任务列表
print("\n4. 测试任务列表 GET /api/todo/tasks/")
r = urllib.request.urlopen('http://localhost:8000/api/todo/tasks/')
data = json.loads(r.read())
print(f"总数: {data['total']}, 当前页: {data['page']}")

# 测试统计
print("\n5. 测试统计信息 /api/todo/stats/")
r = urllib.request.urlopen('http://localhost:8000/api/todo/stats/')
data = json.loads(r.read())
print(json.dumps(data, indent=2, ensure_ascii=False))

print("\n=== 所有API测试通过! ===")
