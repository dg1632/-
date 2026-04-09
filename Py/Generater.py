import pandas as pd
import random

# 定义一些可能的节点名称和关系类型
nodes = [f"Node_{i}" for i in range(1, 201)] # 200个不同的节点
relations = ["投资", "控股", "担保", "合作", "业务往来"]

data = []
for _ in range(1000):
    source = random.choice(nodes)
    target = random.choice(nodes)
    if source != target:
        rel = random.choice(relations)
        data.append([source, target, rel])

# 保存为 edges_1000.csv
df = pd.DataFrame(data, columns=["Source", "Target", "Relation"])
df.to_csv("edges_1000.csv", index=False, encoding="utf-8-sig")
print("成功生成1000条模拟数据！")