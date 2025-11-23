# 数据库设置说明

## 快速开始

### 使用小型测试数据（快速测试）
```bash
# 初始化数据库
python3 init_sqlite_db.py

# 加载小型测试数据
python3 load_sqlite_data.py
```

### 使用大型测试数据（全面测试和演示）
```bash
# 1. 生成大型测试数据
cd db/generated
python3 gen_extended.py

# 2. 返回项目根目录并初始化数据库
cd ../..
python3 init_sqlite_db.py

# 3. 加载大型测试数据
python3 load_generated_data.py
```

## 数据规模

### 小型测试数据（db/data/）
- 用户: 1
- 产品: 6
- 库存: 3
- 购买记录: 3
- 评价: 3
- 购物车: 3

### 大型测试数据（db/generated/）
- 用户: 100
- 产品: 2,000
- 库存: ~5,000（多个卖家销售同一产品）
- 购买记录: 2,500
- 评价: ~1,500（产品和卖家评价）
- 购物车: 300

## 测试账户

### 小型数据
- Email: `icecream@tastes.good`
- Password: `test123`

### 大型数据
- 用户ID 0-99
- Email: 自动生成
- Password: `pass0`, `pass1`, ..., `pass99`

## 数据库文件

- SQLite 数据库文件: `amazon.db`
- 位置: 项目根目录

## 重新初始化

如果需要重新初始化数据库：
```bash
# 删除现有数据库
rm -f amazon.db

# 重新初始化
python3 init_sqlite_db.py
python3 load_generated_data.py  # 或 load_sqlite_data.py
```

## 注意事项

1. 大型数据库文件大小约为 2-5 MB
2. 首次加载大型数据可能需要几秒钟
3. 所有数据都是使用 Faker 库生成的测试数据
4. 数据生成使用固定种子（seed=0），确保可重复性

