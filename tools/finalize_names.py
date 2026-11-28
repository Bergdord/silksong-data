# -*- coding: utf-8 -*-
"""Finalize zh names (journal > titles > manual) and Boss classification.

Writes dump/name_map.json v2: {unit: {zh, en, cat, boss}}
cat: Boss / 小怪 / NPC / 其他
"""
import glob
import json
import os
import sys

sys.path.insert(0, r"E:\blender\丝之歌\tools")
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

DUMP = r"E:\blender\丝之歌\dump"

# ---- Boss set (title-card bosses; overrides category) ----
BOSS = {
    "Abyss Mass Anim", "Clover Dancers Anim", "Conductor Anim", "Coral King Anim",
    "Dock Guard Anim", "Dock Guard Thrower", "First Weaver Anim", "Flower Boss Anim",
    "Garmond Anim", "Garmond Black Threaded Anim", "Giant Centipede Anim",
    "Hornet Boss Anim", "Hunter Queen Anim", "Lace Anim", "Last Judge Anim",
    "Lost Lace Anim", "Mantis Lords Anim", "Mossbone Mother Anim", "Mossbone Mother Cln",
    "Phantom Anim", "Pinstress Boss Anim", "Seth Anim", "Silk Boss Anim",
    "Silk Boss Arm Anim", "Silk Boss DeathEmbrace Anim", "Skull King Anim",
    "Slab Fly Broodmother Anim", "Song Golem Anim", "Song Knight Anim", "Spinner Anim",
    "Splinter Queen Anim", "Tormented Trobbio Anim", "Trobbio Anim",
    "Vampire Gnat Anim", "Zap Nest Anim", "Bone Beast Anim",
}

# ---- official zh from ZH_Titles (unit -> zh) ----
TITLE_ZH = {
    "Ant Merchant Anim": "斯卡尔",
    "Architect Anim": "建筑师",
    "Ballow Diving Bell Anim": "巴洛",
    "Bell Hermit Anim": "钟之隐者",
    "Belltown Greeter Anim": "帕沃",
    "Belltown Greeter Act3 Anim": "帕沃",
    "Belltown Shop Anim": "芙蕾",
    "Blue Assistant Anim": "赞戈",
    "Blue Scientist Anim": "奇洛托",
    "Blue Scientist Sit Anim": "奇洛托",
    "Caravan Lech Anim": "克拉特",
    "Caravan Steed Anim": "旅团坐骑",
    "Caravan Troupe Hunter Anim": "沃葛",
    "Caravan Troupe Leader Anim": "穆什卡",
    "Caravan Troupe Member Anim": "格里什琴",
    "Churchkeeper Anim": "教堂侍女",
    "City Merchant Anim": "朱比拉娜",
    "Courier Short Anim": "蒂普",
    "Courier Tall Anim": "皮尔",
    "Couriers Packless Anim": "信使",
    "Dice Game Anim": "兰布尔",
    "Doctor Fly Anim": "雅纳碧",
    "Dust Traders Anim": "尘商 克鲁尔 & 班金",
    "Enclave Caretaker Anim": "看守者",
    "Fixer Pilgrim Anim": "弗利克",
    "Gilly Anim": "吉莉",
    "Grub Farmer Mimic Anim": "斯金克思",
    "Grub Farmer Anim": "斯堤克斯",
    "Green Prince Kneel Anim": "绿王子",
    "Green Prince Stand Anim": "绿王子",
    "Green Prnce Sit Anim": "绿王子",
    "HH Bartender Anim": "克雷吉",
    "HH Patron Left Anim": "年迈的朝圣者",
    "HH Patron Right Anim": "力竭的朝圣者",
    "Hunter Fan Inside Anim": "努努",
    "Hunter Fan Outside Anim": "努努",
    "Huntress Anim": "女猎手",
    "Huntress Runt Anim": "幼兽",
    "Lady Bug Anim": "洛迪",
    "Last Conductor NPC Anim": "巴拉多尔",
    "Librarian Anim": "卡迪尼乌斯",
    "Mapper Anim": "沙克拉",
    "Mapper Sit Anim": "沙克拉",
    "Moss Creep Anim": "苔藓德鲁伊",
    "Mr Mushroom Anim": "蘑菇先生",
    "Peak Mask Maker Anim": "面具制作师",
    "Pilgrim Fisher NPC Anim": "里德",
    "Pilgrims Rest Shop Anim": "莫特",
    "Pinstress Interior Ground Sit Anim": "针姬",
    "Pinstress Interior NPC Anim": "针姬",
    "Pinstress Interior Sit NPC Anim": "针姬",
    "Seamstress Anim": "织姬",
    "Seth NPC Anim": "赛斯",
    "Seth Stand NPC Anim": "赛斯",
    "Sherma Anim": "谢尔玛",
    "Sherma Caretaker Anim": "谢尔玛",
    "Snail Shamans Anim": "蜗牛萨满",
    "Sprintmaster Anim": "斯威夫特",
    "Steel Sentinel Anim": "梓",
    "Steel Servant Anim": "苏拉",
    "Swamp Shaman Anim": "伟大的格洛",
    "Tiny Brood Mother Anim": "育母幼虫",
    "Wood Witch Anim": "灰根",
    "Bell Beast Child Anim": "幼年钟道兽",
    "Zap Nest Anim": "电荷巢穴",
}

# ---- remaining monsters (descriptive; no official journal/title name) ----
MANUAL_ZH = {
    "Aspid Hatchling Anim": "阿克尼幼体",
    "Aspid Hopper Anim": "阿克尼跳虻",
    "Coral Tendril Anim": "珊瑚触须",
    "Cradle Challenge Pea Anim": "摇篮试炼珠",
    "Gnat Fly Anim": "蚋虻",
    "Hanging Dummies Anim": "悬挂假人",
    "Hollow Shade": "空洞之影",
    "Lilypad Plat Anim": "睡莲浮台",
    "Pilgrim Trap Anim": "朝圣者陷阱",
    "Projectiles": "投射物",
    "Raptured Citadel Anim": "异化圣城",
    "Silk Possession Anim": "灵丝附体",
    "Tiny Moss Fly Anim": "苔藓小飞虫",
    "Vespa Boss Anim": "蜂后维斯帕",
    # variants / props misnamed by fuzzy match
    "Trobbio TrapdoorWatch Anim": "特罗比奥暗门",
    "Bell Goomba Silver Anim": "绒甲虫（银色）",
    "Abyss Grab Tendril Anim": "虚空抓握卷须",
    # misc props / UI
    "Ability Get Thread Anim": "获得丝线特效",
    "Abyss Bounce Pod Anim": "深渊弹跳荚",
    "Alarm Bell Anim": "警钟",
    "Ant Chest Anim": "蚂蚁宝箱",
    "Ant Trap Anim": "蚁群陷阱",
    "Area Titles Anim": "区域标题",
    "Aspid Sac Anim": "阿斯皮囊",
    "Battle Gate Slab Anim": "战斗闸门",
    "Bell Gate Anim": "钟门",
    "Bell Wall Anim": "钟墙",
    "Belltown House Anim": "钟镇小屋",
    "Bone Chest Moss Anim": "骸骨苔藓箱",
    "Bounce Bell Anim New": "弹跳铃",
    "Charm Effect Anim": "护符特效",
    "Chest Anim": "宝箱",
    "City Shard Chest Anim": "城市碎片宝箱",
    "Coin Rocks": "吉欧矿石",
    "Compass Icon Anim": "指南针图标",
    "Coral Crust Wall Anim": "珊瑚壳墙",
    "Crest Get Anim": "获得纹章",
    "Crest_Shrine_Tube_Break_Anim": "纹章神龛破裂",
    "Dust Traps Anim": "尘埃陷阱",
    "Geo": "吉欧",
    "Geo Rocks Deep Outskirts": "吉欧矿石",
    "Harpoon Ring Ant Anim": "鱼叉环（蚁）",
    "Harpoon Ring Citadel Anim": "鱼叉环（圣城）",
    "Harpoon Ring Pinstress Anim": "鱼叉环（针姬）",
    "Harpoon_Ring_Seamstress_Anim": "鱼叉环（织姬）",
    "Health Bugs": "生命虫",
    "Hornet Heart Grab Anim": "大黄蜂取心",
    "Hornet Revenge Crystal Anim": "黄蜂复仇水晶",
    "HUD Extras Anim": "HUD 附加件",
    "HUD anim Steel Soul": "HUD 动画 钢魂",
    "Moss Vine Anim": "苔藓藤蔓",
    "Pilgrim Chest Anim": "朝圣者宝箱",
    "Propellor Anim": "螺旋桨",
    "Ruins Lift Anim": "遗迹升降机",
    "Shellwood Bounce Bloom Anim": "壳木弹跳花",
    "Shellwood Vine Anim": "壳木藤蔓",
    "Silk Heart Anim": "灵丝之心",
    "Slab Cloak Scene Anim": "罪石斗篷场景",
    "Song Lever Anim": "圣咏拉杆",
    "Sprintmaster Bounce Pod Anim": "斯威夫特弹跳荚",
    "Strikes": "打击特效",
    "Strum String Anim": "拨弦",
    "Swamp Bounce Pod Anim": "沼泽弹跳荚",
    "Swamp Trap Anim": "沼泽陷阱",
    "Thick Silk Vine Anim": "粗丝藤",
    "Tiny Dragonfly Anim": "小蜻蜓",
    "UI_Inventory_animations": "UI 背包动画",
    "UI Journal Anim": "UI 图鉴",
    "WaterDrip": "水滴",
    "Water_effects": "水面特效",
    "Weaver WebShot Scene Anim": "织网者喷丝场景",
    "Witch Cluster Vine Anim": "女巫丛藤",
    "Zaza Lone Anim": "扎扎",
    "Bell Fly Anim": "有翼绒甲虫",
    "Hornet Strung Up Anim": "被吊起的大黄蜂",
    "Bone Chest Anim": "骸骨箱",
    "Wisp Bounce Pod Anim": "火灵弹跳荚",
    "Wisp Fireball Anim": "火灵火球",
    "Bagpipers Anim": "风笛手",
    "Bellway Pilgrim Anim": "钟道朝圣者",
    "Bonechurch Shopkeep Anim": "教堂商店店主",
    "Bonetown BG Pilgrims Anim": "背景朝圣者",
    "Bonetown Resident Anim": "骸底镇居民",
    "Caravan Troupe Flea Anim": "旅团跳蚤",
    "Coin Rocks": "吉欧矿石",
    "Enclave Pilgrim Horned Anim": "长角朝圣者",
    "Enclave Pilgrim Small Anim": "小朝圣者",
    "Enclave Pilgrims Simple Anim": "朝圣者们",
    "Flea Games Anim": "跳蚤游戏",
    "Forge Daughter Anim": "熔炉之女",
    "Generic Pilgrims Anim": "朝圣者们",
    "Geo": "吉欧",
    "Geo Rocks Deep Outskirts": "吉欧矿石",
    "Great Gourmand Anim": "伟大的格洛",
    "Harpoon_Ring_Seamstress Anim": "鱼叉环（织姬）",
    "Health Bugs": "生命虫",
    "Memory Spider Anim": "记忆蜘蛛",
    "Memory Weaver Anim": "记忆织网者",
    "Mottled Ant Child Anim": "花斑蚁幼体",
    "Nuu Window Anim": "努努的窗口",
    "Pin Pilgrim Anim": "别针朝圣者",
    "Plinney Inside Anim": "普林尼",
    "Plinney Outside Anim": "普林尼",
    "Relic Dealer Anim": "遗物商人",
    "Sprintmaster Companion Anim": "斯威夫特的伙伴",
    "Strikes": "打击特效",
    "Understore Large Worker Anim": "圣厂大型工虫",
    "Updraft Flier Anim": "上升气流飞虫",
}


def main():
    raw = json.load(open(os.path.join(DUMP, "name_map.json"), encoding="utf-8"))
    nmap = raw.get("mapping") or raw  # old {unit:{zh,en}} or new {unit:{zh,en,cat}}
    out = {}
    zh_count = boss_count = 0
    for fp in sorted(glob.glob(os.path.join(DUMP, "units", "*.json"))):
        d = json.load(open(fp, encoding="utf-8"))
        uname = d["name"]
        ap = d.get("assetPath", "")
        m = nmap.get(uname, {})
        en = m.get("en") or uname.replace(" Anim", "").replace("_", " ")
        zh = m.get("zh") or TITLE_ZH.get(uname) or MANUAL_ZH.get(uname) or ""
        catf = ap.split("/")[2] if len(ap.split("/")) > 3 else "(root)"
        if uname in BOSS:
            cat = "Boss"
        elif catf in ("Hornet Enemies", "Enemies", "Bosses"):
            cat = "小怪"
        elif catf in ("Hornet NPCs", "NPC"):
            cat = "NPC"
        else:
            # judge by known identity: bosses not in folder stay Boss via BOSS set;
            # 'Last Judge Anim' handled by BOSS set. Remaining root items keep 其他
            cat = "其他"
        if zh:
            zh_count += 1
        if cat == "Boss":
            boss_count += 1
        out[uname] = {"zh": zh, "en": en, "cat": cat, "src": ap}
    with open(os.path.join(DUMP, "name_map.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(f"units: {len(out)}  with zh: {zh_count}  bosses: {boss_count}")
    nozh = [u for u, v in out.items() if not v["zh"]]
    print("still no zh:", len(nozh))
    for u in nozh:
        print("  ", u, "|", out[u]["cat"])


if __name__ == "__main__":
    main()
