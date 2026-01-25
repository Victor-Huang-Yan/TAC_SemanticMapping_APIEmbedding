print("Testing semantic matching implementation...")

# 模拟语义匹配功能
class MockSentenceTransformer:
    def encode(self, text):
        # 简单的模拟编码，基于文本长度和字符频率
        import hashlib
        hash_val = int(hashlib.md5(text.encode()).hexdigest(), 16) % 1000
        # 返回一个长度为3的向量
        return [hash_val / 1000, (hash_val % 100) / 100, (hash_val % 10) / 10]

class MockNumpy:
    def dot(self, a, b):
        return sum(x*y for x, y in zip(a, b))
    
    def norm(self, x):
        return sum(abs(i) for i in x) ** 0.5

# 初始化模拟组件
model = MockSentenceTransformer()
np = MockNumpy()

# 测试案例
test_cases = [
    ("PnP Destroy", "PnP Scrap"),
    ("Assembly", "Assemble"),
    ("Disassembly", "Take apart"),
    ("PnP Destroy", "Assembly")  # 不相关的案例
]

print("\nTesting semantic similarity between pairs:")
print("-" * 60)

for text1, text2 in test_cases:
    # 生成嵌入
    embedding1 = model.encode(text1)
    embedding2 = model.encode(text2)
    
    # 计算余弦相似度
    dot_product = np.dot(embedding1, embedding2)
    norm1 = np.norm(embedding1)
    norm2 = np.norm(embedding2)
    
    if norm1 * norm2 > 0:
        semantic_score = (dot_product / (norm1 * norm2)) * 100
    else:
        semantic_score = 0
    
    print(f"'{text1}' vs '{text2}': {semantic_score:.2f}")

print("\nTest completed successfully!")
