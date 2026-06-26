"""
这是一个简单的扑克牌计数器，用于计算牌面值和牌型。
"""

import collections


class PokerGameCounter:
    def __init__(self):
        # 1. 定义单副牌的花色点数（使用 '10' 代替 'T'）
        # 注意：为了方便排序，这里仅定义牌面，实际逻辑中通常不需要花色
        ranks = ['3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A', '2', 'SmallJoker', 'BigJoker']

        # 2. 初始化总牌库 (以掼蛋/双副牌为例，每种牌8张，大小王各2张)
        self.total_deck = collections.Counter()
        for rank in ranks:
            if rank in ['SmallJoker', 'BigJoker']:
                self.total_deck[rank] = 2
            else:
                self.total_deck[rank] = 8  # 4张 * 2副

        # 3. 初始化己方手牌
        self.my_hand = collections.Counter()

        # 4. 初始化已打出的牌（包含桌面上所有可见的牌）
        self.played_cards = collections.Counter()

    def set_hand(self, cards: list):
        """设置初始手牌"""
        self.my_hand = collections.Counter(cards)

    def add_played_cards(self, cards: list):
        """记录打出的牌（无论是自己打的还是对手打的）"""
        self.played_cards.update(cards)

        # 如果自己打出了牌，也要从手牌中扣除
        # 注意：这里假设输入的 cards 包含所有打出的牌。
        # 实际使用中，如果是自己出牌，建议单独调用 remove_from_hand
        for card in cards:
            if self.my_hand[card] > 0:
                self.my_hand.subtract({card: 1})

    def remove_from_hand(self, cards: list):
        """专门用于自己出牌：从手牌移除，并加入已打出的牌"""
        for card in cards:
            if self.my_hand[card] > 0:
                self.my_hand.subtract({card: 1})
                self.played_cards.update({card: 1})
            else:
                print(f"警告: 手牌中不存在 {card}，无法打出")

    def get_remaining_pool(self):
        """
        【核心功能】计算外部剩余牌池
        逻辑：剩余 = 总牌库 - 己方手牌 - 已打出的牌
        """
        remaining = self.total_deck - self.my_hand - self.played_cards
        return remaining

    def show_status(self):
        """打印当前局势分析"""
        remaining = self.get_remaining_pool()

        print("--- 📊 牌局状态分析 ---")

        # 1. 显示己方手牌
        my_cards_str = sorted(self.my_hand.elements())
        print(f"🖐️ 己方手牌 ({len(my_cards_str)}张): {my_cards_str}")

        # 2. 显示外部关键牌统计
        print("❓ 外部剩余关键牌 (对手可能持有的):")
        # 按牌力顺序显示
        order = ['2', 'A', 'K', 'Q', 'J', '10', '9', '8', '7', '6', '5', '4', '3', 'BigJoker', 'SmallJoker']
        for rank in order:
            count = remaining[rank]
            if count > 0:
                print(f"   {rank}: {count} 张")
        print("-----------------------")


# --- 使用示例 ---

# 1. 初始化记牌器
counter = PokerGameCounter()

# 2. 模拟发牌 (假设这是你的起手牌)
my_starting_hand = ['A', 'A', 'A', 'A', 'K', 'K', '10', '10', '5', 'SmallJoker', 'BigJoker']
counter.set_hand(my_starting_hand)

# 3. 模拟第一轮出牌
# 上家出了一对5，我出了一对10
counter.add_played_cards(['5', '5'])  # 对手出牌
counter.remove_from_hand(['10', '10'])  # 我出牌
counter.remove_from_hand(['5'])  # 我出牌
counter.remove_from_hand(['A', 'A', 'A', 'A'])  # 我出牌
counter.add_played_cards(['2', '2', '2', '2'])  # 对手出牌

# 4. 查看结果
counter.show_status()