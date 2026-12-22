/* 九镇体检 · 原始数据（由 input/generate.py 生成，请勿手改；只含原始读数，不含派生值）。 */
window.QINGWU_DATA = {
 "meta": {
  "id": "qingwu-nine-towns-checkup",
  "title": "九镇体检",
  "subtitle": "2026 青梧地区宜居指数报告",
  "brand": "青梧规划院",
  "brandEn": "QINGWU PLANNING INSTITUTE",
  "year": 2026,
  "region": "青梧地区",
  "edition": "2026 年度体检 · 虚构样本",
  "release": "2026-12-22",
  "townCount": 9,
  "indicatorCount": 12,
  "readingCount": 108,
  "defaultView": "map",
  "defaultTown": "s1",
  "views": [
   {
    "id": "map",
    "name": "舆图",
    "en": "ATLAS",
    "subtitle": "九镇体检舆图 · 一镇一环"
   },
   {
    "id": "radar",
    "name": "雷达",
    "en": "RADAR",
    "subtitle": "十二维相对得分 · 九镇轮廓"
   },
   {
    "id": "fall",
    "name": "瀑布",
    "en": "CASCADE",
    "subtitle": "十二项加权贡献如何累加成综合分"
   },
   {
    "id": "chord",
    "name": "弦图",
    "en": "CHORD",
    "subtitle": "长板与短板的距离"
   },
   {
    "id": "sheet",
    "name": "体检单",
    "en": "SCORECARD",
    "subtitle": "九镇 × 十二项达标对照"
   }
  ],
  "dimensions": [
   {
    "id": "H",
    "name": "居住",
    "weight": 25
   },
   {
    "id": "M",
    "name": "出行",
    "weight": 25
   },
   {
    "id": "S",
    "name": "服务",
    "weight": 25
   },
   {
    "id": "E",
    "name": "环境",
    "weight": 25
   }
  ],
  "speeds": [
   0.5,
   1,
   2
  ],
  "transition": {
   "view": 600,
   "town": 420,
   "item": 260,
   "click": 280
  },
  "play": {
   "baseMs": 1400,
   "reducedMs": 1200
  },
  "note": "虚构合成数据，仅用于 Visual Coding 出题与评测；镇名、指标与读数均不对应真实统计。"
 },
 "towns": [
  {
   "id": "s1",
   "name": "松渡镇",
   "tag": "河港老镇",
   "blurb": "河港渡口，通勤尚可，慢行与文体各差一点",
   "u": 0.235,
   "v": 0.235
  },
  {
   "id": "s2",
   "name": "石泉镇",
   "tag": "山麓新城",
   "blurb": "住房宽敞、空气好，公共服务是短板",
   "u": 0.455,
   "v": 0.155
  },
  {
   "id": "s3",
   "name": "梅坞镇",
   "tag": "文旅名镇",
   "blurb": "学位与医疗强，房价与租金偏高",
   "u": 0.69,
   "v": 0.205
  },
  {
   "id": "s4",
   "name": "竹汀镇",
   "tag": "竹洲新区",
   "blurb": "学位好，住房与租金偏紧",
   "u": 0.865,
   "v": 0.455
  },
  {
   "id": "s5",
   "name": "芦湾镇",
   "tag": "芦荡远郊",
   "blurb": "住房宽裕，出行与公共服务偏弱",
   "u": 0.775,
   "v": 0.79
  },
  {
   "id": "s6",
   "name": "茶岭镇",
   "tag": "茶山慢城",
   "blurb": "环境与慢行最好，医疗覆盖不足",
   "u": 0.575,
   "v": 0.805
  },
  {
   "id": "s7",
   "name": "杏坂镇",
   "tag": "杏坡工镇",
   "blurb": "房价友好，空气与噪声拖后腿",
   "u": 0.355,
   "v": 0.805
  },
  {
   "id": "s8",
   "name": "柳坪镇",
   "tag": "柳岸水乡",
   "blurb": "住房与租金友好，学位覆盖不足",
   "u": 0.15,
   "v": 0.665
  },
  {
   "id": "s9",
   "name": "桃溪镇",
   "tag": "中心城区",
   "blurb": "出行与服务最强，住房最紧",
   "u": 0.4,
   "v": 0.49
  }
 ],
 "indicators": [
  {
   "id": "i1",
   "name": "房价收入比",
   "short": "房价",
   "dim": "H",
   "unit": "倍",
   "dir": -1,
   "weight": 9,
   "target": 9.0,
   "decimals": 1,
   "definition": "家庭年收入与住房总价之比，越低越好"
  },
  {
   "id": "i2",
   "name": "人均住房面积",
   "short": "住房",
   "dim": "H",
   "unit": "㎡",
   "dir": 1,
   "weight": 8,
   "target": 32.0,
   "decimals": 1,
   "definition": "常住人口人均住房建筑面积"
  },
  {
   "id": "i3",
   "name": "租金收入比",
   "short": "租金",
   "dim": "H",
   "unit": "%",
   "dir": -1,
   "weight": 8,
   "target": 25.0,
   "decimals": 1,
   "definition": "月租金中位数占家庭月收入之比，越低越好"
  },
  {
   "id": "i4",
   "name": "通勤时长",
   "short": "通勤",
   "dim": "M",
   "unit": "分钟",
   "dir": -1,
   "weight": 9,
   "target": 40.0,
   "decimals": 1,
   "definition": "单程通勤时间中位数，越低越好"
  },
  {
   "id": "i5",
   "name": "公交站点覆盖",
   "short": "公交",
   "dim": "M",
   "unit": "%",
   "dir": 1,
   "weight": 8,
   "target": 80.0,
   "decimals": 0,
   "definition": "500 米内设公交站点的居住用地占比"
  },
  {
   "id": "i6",
   "name": "慢行友好度",
   "short": "慢行",
   "dim": "M",
   "unit": "分",
   "dir": 1,
   "weight": 8,
   "target": 75.0,
   "decimals": 0,
   "definition": "步行与骑行环境综合评分（百分制）"
  },
  {
   "id": "i7",
   "name": "学位覆盖率",
   "short": "学位",
   "dim": "S",
   "unit": "%",
   "dir": 1,
   "weight": 9,
   "target": 90.0,
   "decimals": 1,
   "definition": "义务教育学位供给覆盖率"
  },
  {
   "id": "i8",
   "name": "医疗15分钟可达",
   "short": "医疗",
   "dim": "S",
   "unit": "%",
   "dir": 1,
   "weight": 8,
   "target": 85.0,
   "decimals": 1,
   "definition": "15 分钟可达基层医疗机构的常住人口占比"
  },
  {
   "id": "i9",
   "name": "文体设施密度",
   "short": "文体",
   "dim": "S",
   "unit": "个/万人",
   "dir": 1,
   "weight": 8,
   "target": 4.5,
   "decimals": 1,
   "definition": "每万人拥有文体设施数量"
  },
  {
   "id": "i10",
   "name": "空气质量优良率",
   "short": "空气",
   "dim": "E",
   "unit": "%",
   "dir": 1,
   "weight": 9,
   "target": 88.0,
   "decimals": 1,
   "definition": "全年空气质量优良天数占比"
  },
  {
   "id": "i11",
   "name": "人均公园绿地",
   "short": "绿地",
   "dim": "E",
   "unit": "㎡",
   "dir": 1,
   "weight": 8,
   "target": 12.0,
   "decimals": 1,
   "definition": "常住人口人均公园绿地面积"
  },
  {
   "id": "i12",
   "name": "夜间噪声达标率",
   "short": "噪声",
   "dim": "E",
   "unit": "%",
   "dir": 1,
   "weight": 8,
   "target": 90.0,
   "decimals": 0,
   "definition": "夜间功能区噪声达标监测点占比"
  }
 ],
 "readings": [
  {
   "town": "s1",
   "item": "i1",
   "value": 9.8
  },
  {
   "town": "s1",
   "item": "i2",
   "value": 33.5
  },
  {
   "town": "s1",
   "item": "i3",
   "value": 24.6
  },
  {
   "town": "s1",
   "item": "i4",
   "value": 38.0
  },
  {
   "town": "s1",
   "item": "i5",
   "value": 82
  },
  {
   "town": "s1",
   "item": "i6",
   "value": 74
  },
  {
   "town": "s1",
   "item": "i7",
   "value": 89
  },
  {
   "town": "s1",
   "item": "i8",
   "value": 84
  },
  {
   "town": "s1",
   "item": "i9",
   "value": 4.4
  },
  {
   "town": "s1",
   "item": "i10",
   "value": 91
  },
  {
   "town": "s1",
   "item": "i11",
   "value": 13.6
  },
  {
   "town": "s1",
   "item": "i12",
   "value": 89
  },
  {
   "town": "s2",
   "item": "i1",
   "value": 8.6
  },
  {
   "town": "s2",
   "item": "i2",
   "value": 40.2
  },
  {
   "town": "s2",
   "item": "i3",
   "value": 21.8
  },
  {
   "town": "s2",
   "item": "i4",
   "value": 32.0
  },
  {
   "town": "s2",
   "item": "i5",
   "value": 71
  },
  {
   "town": "s2",
   "item": "i6",
   "value": 69
  },
  {
   "town": "s2",
   "item": "i7",
   "value": 80
  },
  {
   "town": "s2",
   "item": "i8",
   "value": 72
  },
  {
   "town": "s2",
   "item": "i9",
   "value": 3.6
  },
  {
   "town": "s2",
   "item": "i10",
   "value": 95
  },
  {
   "town": "s2",
   "item": "i11",
   "value": 16.2
  },
  {
   "town": "s2",
   "item": "i12",
   "value": 93
  },
  {
   "town": "s3",
   "item": "i1",
   "value": 12.4
  },
  {
   "town": "s3",
   "item": "i2",
   "value": 34.0
  },
  {
   "town": "s3",
   "item": "i3",
   "value": 28.4
  },
  {
   "town": "s3",
   "item": "i4",
   "value": 36.0
  },
  {
   "town": "s3",
   "item": "i5",
   "value": 88
  },
  {
   "town": "s3",
   "item": "i6",
   "value": 82
  },
  {
   "town": "s3",
   "item": "i7",
   "value": 95
  },
  {
   "town": "s3",
   "item": "i8",
   "value": 93
  },
  {
   "town": "s3",
   "item": "i9",
   "value": 5.8
  },
  {
   "town": "s3",
   "item": "i10",
   "value": 93
  },
  {
   "town": "s3",
   "item": "i11",
   "value": 14.8
  },
  {
   "town": "s3",
   "item": "i12",
   "value": 91
  },
  {
   "town": "s4",
   "item": "i1",
   "value": 11.5
  },
  {
   "town": "s4",
   "item": "i2",
   "value": 30.4
  },
  {
   "town": "s4",
   "item": "i3",
   "value": 30.0
  },
  {
   "town": "s4",
   "item": "i4",
   "value": 45.5
  },
  {
   "town": "s4",
   "item": "i5",
   "value": 84
  },
  {
   "town": "s4",
   "item": "i6",
   "value": 79
  },
  {
   "town": "s4",
   "item": "i7",
   "value": 93
  },
  {
   "town": "s4",
   "item": "i8",
   "value": 88.5
  },
  {
   "town": "s4",
   "item": "i9",
   "value": 5.0
  },
  {
   "town": "s4",
   "item": "i10",
   "value": 88.5
  },
  {
   "town": "s4",
   "item": "i11",
   "value": 11.0
  },
  {
   "town": "s4",
   "item": "i12",
   "value": 86
  },
  {
   "town": "s5",
   "item": "i1",
   "value": 8.4
  },
  {
   "town": "s5",
   "item": "i2",
   "value": 36.4
  },
  {
   "town": "s5",
   "item": "i3",
   "value": 20.2
  },
  {
   "town": "s5",
   "item": "i4",
   "value": 52.0
  },
  {
   "town": "s5",
   "item": "i5",
   "value": 63
  },
  {
   "town": "s5",
   "item": "i6",
   "value": 61
  },
  {
   "town": "s5",
   "item": "i7",
   "value": 76
  },
  {
   "town": "s5",
   "item": "i8",
   "value": 70
  },
  {
   "town": "s5",
   "item": "i9",
   "value": 2.8
  },
  {
   "town": "s5",
   "item": "i10",
   "value": 94
  },
  {
   "town": "s5",
   "item": "i11",
   "value": 15.5
  },
  {
   "town": "s5",
   "item": "i12",
   "value": 92
  },
  {
   "town": "s6",
   "item": "i1",
   "value": 9.1
  },
  {
   "town": "s6",
   "item": "i2",
   "value": 37.8
  },
  {
   "town": "s6",
   "item": "i3",
   "value": 23.5
  },
  {
   "town": "s6",
   "item": "i4",
   "value": 34.0
  },
  {
   "town": "s6",
   "item": "i5",
   "value": 74
  },
  {
   "town": "s6",
   "item": "i6",
   "value": 87
  },
  {
   "town": "s6",
   "item": "i7",
   "value": 85
  },
  {
   "town": "s6",
   "item": "i8",
   "value": 79
  },
  {
   "town": "s6",
   "item": "i9",
   "value": 4.1
  },
  {
   "town": "s6",
   "item": "i10",
   "value": 97
  },
  {
   "town": "s6",
   "item": "i11",
   "value": 17.0
  },
  {
   "town": "s6",
   "item": "i12",
   "value": 95
  },
  {
   "town": "s7",
   "item": "i1",
   "value": 8.2
  },
  {
   "town": "s7",
   "item": "i2",
   "value": 31.6
  },
  {
   "town": "s7",
   "item": "i3",
   "value": 22.9
  },
  {
   "town": "s7",
   "item": "i4",
   "value": 38.0
  },
  {
   "town": "s7",
   "item": "i5",
   "value": 76
  },
  {
   "town": "s7",
   "item": "i6",
   "value": 65
  },
  {
   "town": "s7",
   "item": "i7",
   "value": 82
  },
  {
   "town": "s7",
   "item": "i8",
   "value": 76
  },
  {
   "town": "s7",
   "item": "i9",
   "value": 3.9
  },
  {
   "town": "s7",
   "item": "i10",
   "value": 80
  },
  {
   "town": "s7",
   "item": "i11",
   "value": 9.2
  },
  {
   "town": "s7",
   "item": "i12",
   "value": 78
  },
  {
   "town": "s8",
   "item": "i1",
   "value": 7.9
  },
  {
   "town": "s8",
   "item": "i2",
   "value": 39.2
  },
  {
   "town": "s8",
   "item": "i3",
   "value": 19.2
  },
  {
   "town": "s8",
   "item": "i4",
   "value": 43.0
  },
  {
   "town": "s8",
   "item": "i5",
   "value": 68
  },
  {
   "town": "s8",
   "item": "i6",
   "value": 76
  },
  {
   "town": "s8",
   "item": "i7",
   "value": 78.5
  },
  {
   "town": "s8",
   "item": "i8",
   "value": 82
  },
  {
   "town": "s8",
   "item": "i9",
   "value": 3.3
  },
  {
   "town": "s8",
   "item": "i10",
   "value": 92
  },
  {
   "town": "s8",
   "item": "i11",
   "value": 13.0
  },
  {
   "town": "s8",
   "item": "i12",
   "value": 89
  },
  {
   "town": "s9",
   "item": "i1",
   "value": 12.8
  },
  {
   "town": "s9",
   "item": "i2",
   "value": 27.2
  },
  {
   "town": "s9",
   "item": "i3",
   "value": 31.2
  },
  {
   "town": "s9",
   "item": "i4",
   "value": 28.0
  },
  {
   "town": "s9",
   "item": "i5",
   "value": 92
  },
  {
   "town": "s9",
   "item": "i6",
   "value": 85
  },
  {
   "town": "s9",
   "item": "i7",
   "value": 97
  },
  {
   "town": "s9",
   "item": "i8",
   "value": 96
  },
  {
   "town": "s9",
   "item": "i9",
   "value": 6.2
  },
  {
   "town": "s9",
   "item": "i10",
   "value": 88
  },
  {
   "town": "s9",
   "item": "i11",
   "value": 8.4
  },
  {
   "town": "s9",
   "item": "i12",
   "value": 82
  }
 ]
};
