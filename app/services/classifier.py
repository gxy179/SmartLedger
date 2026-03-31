"""智能交易分类服务 - 基于关键词匹配自动为交易记录分类"""

CATEGORY_KEYWORDS = {
    "人工成本": ["工资", "薪资", "社保", "公积金", "奖金", "绩效", "补贴", "津贴", "加班费", "劳务费"],
    "差旅费": ["差旅", "机票", "火车票", "高铁", "酒店", "住宿", "出差", "交通", "打车", "滴滴", "出租车"],
    "办公费": ["办公", "文具", "打印", "复印", "耗材", "办公用品", "纸张", "墨盒"],
    "业务招待费": ["餐饮", "聚餐", "招待", "宴请", "茶歇", "礼品", "送礼"],
    "租赁费": ["房租", "租金", "租赁", "物业", "水电", "电费", "水费", "暖气"],
    "通讯费": ["电话", "话费", "宽带", "网络", "流量", "通讯"],
    "广告费": ["广告", "推广", "营销", "宣传", "品牌", "投放", "竞价"],
    "研发费用": ["研发", "开发", "软件", "服务器", "云服务", "域名", "技术"],
    "税费": ["税", "增值税", "所得税", "印花税", "税款", "税金"],
    "折旧摊销": ["折旧", "摊销", "固定资产"],
    "销售收入": ["销售", "营收", "收入", "回款", "货款", "服务费收入", "咨询收入"],
    "投资收益": ["利息", "分红", "投资收益", "理财", "收益"],
    "其他收入": ["补助", "退款", "赔偿", "其他收入"],
    "采购成本": ["采购", "进货", "原材料", "库存", "物料", "商品"],
    "维修费": ["维修", "修理", "保养", "维护"],
}

TYPE_KEYWORDS = {
    "income": ["收入", "回款", "销售", "营收", "利息", "分红", "补助", "退款", "收益", "到账"],
    "expense": ["支出", "付款", "采购", "费用", "成本", "税", "工资", "租金", "报销"],
}


def classify_transaction(description: str, amount: float = 0) -> dict:
    """根据交易描述智能分类，返回 {category, type}"""
    desc = description.strip()

    category = _match_category(desc)
    tx_type = _match_type(desc, category, amount)

    return {"category": category, "type": tx_type}


def _match_category(description: str) -> str:
    best_match = "未分类"
    best_score = 0

    for category, keywords in CATEGORY_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in description)
        if score > best_score:
            best_score = score
            best_match = category

    return best_match


def _match_type(description: str, category: str, amount: float) -> str:
    income_categories = {"销售收入", "投资收益", "其他收入"}
    if category in income_categories:
        return "income"

    income_score = sum(1 for kw in TYPE_KEYWORDS["income"] if kw in description)
    expense_score = sum(1 for kw in TYPE_KEYWORDS["expense"] if kw in description)

    if income_score > expense_score:
        return "income"
    if expense_score > income_score:
        return "expense"

    return "income" if amount > 0 else "expense"


def classify_batch(transactions: list[dict]) -> list[dict]:
    """批量分类交易记录"""
    for tx in transactions:
        result = classify_transaction(tx.get("description", ""), tx.get("amount", 0))
        tx["category"] = result["category"]
        tx["type"] = result["type"]
    return transactions
