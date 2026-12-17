/* 示例数据与静态配置。接入后端时替换这里即可。 */
(() => {
  'use strict';

  const SX = window.SX = window.SX || {};
  const data = SX.data = {};

  data.STORAGE_KEYS = {
    customPlans: 'shixing_custom_plans_v1',
    planOverrides: 'shixing_plan_overrides_v1',
    favorites: 'shixing_favorites_v1',
    inviteDismissed: 'shixing_invite_dismissed_v1',
  };

  data.CURRENT_USER = { name: '林之遥', initial: '遥', color: 'amber' };

  data.cityCodes = {
    北京: 'BJS', 上海: 'SHA', 广州: 'CAN', 深圳: 'SZX', 成都: 'CTU', 重庆: 'CKG',
    西安: 'XIY', 杭州: 'HGH', 厦门: 'XMN', 大理: 'DLU', 昆明: 'KMG', 丽江: 'LJG',
    青岛: 'TAO', 泉州: 'JJN', 南京: 'NKG', 武汉: 'WUH', 长沙: 'CSX', 三亚: 'SYX',
    桂林: 'KWL', 贵阳: 'KWE', 哈尔滨: 'HRB', 天津: 'TSN', 苏州: 'SZV',
  };

  data.cityImages = {
    成都: 'dest-chengdu.svg',
    大理: 'dest-dali.svg',
    厦门: 'dest-xiamen.svg',
    西安: 'dest-xian.svg',
    杭州: 'dest-hangzhou.svg',
    重庆: 'dest-chongqing.svg',
    泉州: 'dest-xiamen.svg',
    青岛: 'dest-xiamen.svg',
  };

  data.TYPE_META = {
    spot: { label: '景点', icon: 'icon-pin' },
    food: { label: '吃饭', icon: 'icon-bowl' },
    transit: { label: '交通', icon: 'icon-train' },
    stay: { label: '住宿', icon: 'icon-bed' },
  };

  data.STATUS_META = {
    planning: { label: '正在计划', className: 'status-planning' },
    soon: { label: '即将出发', className: 'status-soon' },
    draft: { label: '灵感草稿', className: 'status-draft' },
    custom: { label: '草稿', className: 'status-draft' },
  };

  data.BUDGET_META = [
    { key: 'transport', label: '交通', dot: 'dot-transport', color: '#2947ff' },
    { key: 'stay', label: '住宿', dot: 'dot-stay', color: '#0b0d0c' },
    { key: 'food', label: '吃饭', dot: 'dot-food', color: '#ff4d00' },
    { key: 'ticket', label: '门票', dot: 'dot-ticket', color: '#d8ff3e' },
  ];

data.samplePlans = {
  chengdu: {
    id: 'chengdu',
    title: '成都，绕进巷子吃四天',
    destination: '成都',
    region: '四川',
    status: 'planning',
    startDate: '2026-12-18',
    endDate: '2026-12-21',
    daysCount: 4,
    nights: 3,
    members: [
      { name: '林之遥', initial: '遥', color: 'amber', role: '创建者', online: true },
      { name: '陈屿', initial: '屿', color: 'teal', role: '可编辑', online: true },
      { name: '苏小满', initial: '满', color: 'rose', role: '可查看', online: false },
    ],
    budget: { transport: 1200, stay: 800, food: 420, ticket: 260, people: 2 },
    checklist: [
      { label: '带好身份证和学生证', done: true },
      { label: '预约大熊猫基地', done: true },
      { label: '充电宝充满电', done: false },
      { label: '带一件防风外套', done: false },
    ],
    tip: '12 月的成都湿冷，带一件防风外套。茶馆里坐久了会凉，记得点一杯热的茉莉花茶。',
    days: [
      {
        id: 'd1', tabDate: '12.18', dateLabel: '12月18日', weekday: '周五', title: '抵达成都 · 老城慢游',
        items: [
          { id: 'c1', time: '09:10', duration: '30 分钟', type: 'transit', title: '成都东站 → 春熙路', note: '高铁 G8502 到站后坐地铁 2 号线，出站步行 5 分钟到民宿。', meta: '成都东站', tag: '已订票' },
          { id: 'c2', time: '12:00', duration: '1.5 小时', type: 'food', title: '明婷饭店 · 第一顿川菜', note: '提前订了 12:00 的位子，招牌脑花豆腐和蒜泥白肉都要点。', meta: '太升南路', tag: '已订位' },
          { id: 'c3', time: '15:00', duration: '2 小时', type: 'spot', title: '人民公园 · 鹤鸣茶社', note: '喝盖碗茶，体验一次采耳，不赶时间。', meta: '距住处 1.2km', tag: '慢慢坐' },
          { id: 'c4', time: '19:30', duration: '', type: 'spot', title: '太古里 & 春熙路夜逛', note: '晚饭后随便走走，看裸眼 3D 大屏，顺便买杯冰粉。', meta: '春熙路商圈', tag: '' },
        ],
      },
      {
        id: 'd2', tabDate: '12.19', dateLabel: '12月19日', weekday: '周六', title: '老城与烟火 · 去看滚滚',
        items: [
          { id: 'c5', time: '07:45', duration: '40 分钟', type: 'transit', title: '打车去大熊猫基地', note: '建议 7:45 出发，避开早高峰，也能赶上熊猫的早饭时间。', meta: '成华区', tag: '早起一次' },
          { id: 'c6', time: '08:30', duration: '4 小时', type: 'spot', title: '大熊猫繁育研究基地', note: '先坐观光车到月亮产房，再慢慢往下走，不用走回头路。', meta: '熊猫大道', tag: '已预约', tagType: 'tag-orange' },
          { id: 'c7', time: '13:30', duration: '1.5 小时', type: 'food', title: '宽窄巷子 · 甜水面', note: '不追网红店，钻进旁边的巷子找小馆子，甜水面只要 10 块。', meta: '宽窄巷子', tag: '' },
          { id: 'c8', time: '16:00', duration: '3 小时', type: 'spot', title: '奎星楼街 & 小通巷', note: '逛独立小店，晚上在附近吃串串，记得留胃给蛋烘糕。', meta: '青羊区', tag: '' },
        ],
      },
      {
        id: 'd3', tabDate: '12.20', dateLabel: '12月20日', weekday: '周日', title: '青城山一日 · 去山里呼吸',
        items: [
          { id: 'c9', time: '08:00', duration: '1.5 小时', type: 'transit', title: '包车前往青城山', note: '酒店门口上车，车程约 1.5 小时，路上可以补个觉。', meta: '约 68km', tag: '已包车' },
          { id: 'c10', time: '10:00', duration: '5 小时', type: 'spot', title: '青城前山', note: '走月城湖—上清宫—老君阁，留足 4 小时，山里的雾很好看。', meta: '都江堰市', tag: '门票 ¥80' },
          { id: 'c11', time: '17:00', duration: '1.5 小时', type: 'food', title: '青城山下 · 老腊肉', note: '下山后吃一顿热乎的，再慢慢回成都。', meta: '青城山镇', tag: '' },
        ],
      },
      {
        id: 'd4', tabDate: '12.21', dateLabel: '12月21日', weekday: '周一', title: '慢慢收尾 · 带一点成都回家',
        items: [
          { id: 'c12', time: '10:00', duration: '2 小时', type: 'spot', title: '武侯祠 & 锦里', note: '红墙竹影拍照，锦里只逛不买，把时间留给旁边的小街。', meta: '武侯区', tag: '' },
          { id: 'c13', time: '13:00', duration: '1 小时', type: 'food', title: '小谭豆花', note: '最后一碗咸豆花，再去买点兔头和茶叶当伴手礼。', meta: '西大街', tag: '本地人推荐' },
          { id: 'c14', time: '16:40', duration: '30 分钟', type: 'transit', title: '成都东站返程', note: '提前 40 分钟进站，伴手礼别忘了托运。', meta: '地铁 2 号线', tag: '已订票' },
        ],
      },
    ],
  },

  xiamen: {
    id: 'xiamen',
    title: '厦门，沿着海走',
    destination: '厦门',
    region: '福建',
    status: 'soon',
    startDate: '2027-01-02',
    endDate: '2027-01-04',
    daysCount: 3,
    nights: 2,
    members: [
      { name: '陈屿', initial: '屿', color: 'teal', role: '创建者', online: true },
      { name: '苏小满', initial: '满', color: 'rose', role: '可编辑', online: true },
      { name: '林之遥', initial: '遥', color: 'amber', role: '可编辑', online: false },
    ],
    budget: { transport: 980, stay: 720, food: 460, ticket: 220, people: 3 },
    checklist: [
      { label: '抢鼓浪屿船票', done: true },
      { label: '订曾厝垵的海边民宿', done: true },
      { label: '带防晒和墨镜', done: false },
      { label: '下载离线地图', done: false },
    ],
    tip: '鼓浪屿的船票要提前在官方渠道买，旺季当天基本买不到。环岛路骑行可以从曾厝垵出发，傍晚的风最舒服。',
    days: [
      {
        id: 'x1', tabDate: '01.02', dateLabel: '1月2日', weekday: '周六', title: '抵达 · 去沙坡尾吹海风',
        items: [
          { id: 'x1a', time: '10:20', duration: '50 分钟', type: 'transit', title: '厦门北站 → 沙坡尾', note: '地铁 1 号线转公交，路过集美学村时可以看一段海。', meta: '厦门北站', tag: '已订票' },
          { id: 'x1b', time: '14:30', duration: '1.5 小时', type: 'food', title: '沙坡尾 · 海蛎煎', note: '找一家门口摆着小板凳的店，配一碗沙茶面。', meta: '思明区', tag: '本地人推荐' },
          { id: 'x1c', time: '17:30', duration: '1 小时', type: 'spot', title: '演武大桥观景平台', note: '看落日和双子塔亮灯，风很大，记得把帽子拿稳。', meta: '环岛南路', tag: '' },
        ],
      },
      {
        id: 'x2', tabDate: '01.03', dateLabel: '1月3日', weekday: '周日', title: '环岛路 · 在鼓浪屿迷路',
        items: [
          { id: 'x2a', time: '08:30', duration: '30 分钟', type: 'transit', title: '邮轮中心码头 → 鼓浪屿', note: '船票已出，提前 30 分钟到码头，带好身份证。', meta: '邮轮中心', tag: '已订票' },
          { id: 'x2b', time: '09:30', duration: '4 小时', type: 'spot', title: '鼓浪屿老别墅散步', note: '不去挤日光岩，走福建路和笔山路，巷子里更安静。', meta: '鼓浪屿', tag: '绕进去' },
          { id: 'x2c', time: '15:00', duration: '1 小时', type: 'food', title: '龙头路 · 鱼丸汤', note: '只吃一家老店，其余时间留给海边的长椅。', meta: '龙头路', tag: '' },
          { id: 'x2d', time: '17:30', duration: '2 小时', type: 'spot', title: '环岛路骑行', note: '从曾厝垵借一辆共享单车，骑到黄厝看晚霞。', meta: '环岛路', tag: '看日落' },
        ],
      },
      {
        id: 'x3', tabDate: '01.04', dateLabel: '1月4日', weekday: '周一', title: '八市 · 带一点海味回家',
        items: [
          { id: 'x3a', time: '09:00', duration: '2 小时', type: 'food', title: '八市 · 逛早市', note: '吃一碗面线糊，买点海产干货，记得砍价。', meta: '第八市场', tag: '早市' },
          { id: 'x3b', time: '12:00', duration: '1.5 小时', type: 'spot', title: '中山路骑楼', note: '不买特产，只看骑楼和老字号招牌，找家咖啡馆坐一会儿。', meta: '中山路', tag: '' },
          { id: 'x3c', time: '15:30', duration: '40 分钟', type: 'transit', title: '厦门北站返程', note: '提前 45 分钟到站，海蛎煎的香味会一路跟着你。', meta: '地铁 1 号线', tag: '已订票' },
        ],
      },
    ],
  },

  dali: {
    id: 'dali',
    title: '去大理，吹吹风',
    destination: '大理',
    region: '云南',
    status: 'draft',
    startDate: null,
    endDate: null,
    daysCount: 4,
    nights: 3,
    members: [{ name: '林之遥', initial: '遥', color: 'amber', role: '创建者', online: true }],
    budget: { transport: 0, stay: 0, food: 0, ticket: 0, people: 1 },
    checklist: [
      { label: '查一查机票价格', done: false },
      { label: '选一间能看见洱海的民宿', done: false },
      { label: '问陈屿要不要一起', done: false },
      { label: '留一天什么也不做', done: false },
    ],
    tip: '如果只在古城和洱海边待着，三天也够。但喜洲和沙溪值得多留一天，最好租车，慢慢开。',
    days: [
      {
        id: 'l1', tabDate: '待定', dateLabel: '日期待定', weekday: '第一天', title: '抵达大理 · 古城里住下',
        items: [
          { id: 'l1a', time: '14:00', duration: '', type: 'stay', title: '大理古城 · 找一间小院', note: '想住能看到苍山的房间，先收藏几家，等日期定下来再订。', meta: '大理古城', tag: '待预订' },
          { id: 'l1b', time: '18:00', duration: '', type: 'food', title: '古城里吃一顿菌子火锅', note: '雨季才有新鲜的菌子，其他季节就吃酸辣鱼。', meta: '人民路', tag: '想吃' },
        ],
      },
      {
        id: 'l2', tabDate: '待定', dateLabel: '日期待定', weekday: '第二天', title: '环洱海 · 在喜洲停下来',
        items: [
          { id: 'l2a', time: '09:00', duration: '', type: 'transit', title: '租车环洱海', note: '顺时针走，先到才村，再到喜洲，路上随时停。', meta: '洱海生态廊道', tag: '' },
          { id: 'l2b', time: '12:00', duration: '', type: 'food', title: '喜洲 · 破酥粑粑', note: '甜的咸的各买一个，坐在稻田边吃完。', meta: '喜洲古镇', tag: '想吃' },
        ],
      },
      {
        id: 'l3', tabDate: '待定', dateLabel: '日期待定', weekday: '第三天', title: '沙溪 · 把时间调慢',
        items: [
          { id: 'l3a', time: '10:00', duration: '', type: 'spot', title: '沙溪古镇', note: '从喜洲开过去约 2 小时，古戏台和寺登街都值得慢慢走。', meta: '剑川县', tag: '' },
          { id: 'l3b', time: '16:00', duration: '', type: 'food', title: '先锋书局 · 喝一杯咖啡', note: '在粮仓改成的书店里坐一会儿，等夕阳。', meta: '沙溪', tag: '' },
        ],
      },
      {
        id: 'l4', tabDate: '待定', dateLabel: '日期待定', weekday: '第四天', title: '回古城 · 买一束花',
        items: [
          { id: 'l4a', time: '10:00', duration: '', type: 'spot', title: '大理古城闲逛', note: '去北门菜市场买一束花，再去床单厂艺术区看看。', meta: '大理古城', tag: '' },
          { id: 'l4b', time: '15:00', duration: '', type: 'transit', title: '去机场 / 高铁站', note: '回程时间待定，先把这一天留空。', meta: '待定', tag: '' },
        ],
      },
    ],
  },
};

  data.imageForCity = (city) => data.cityImages[city] || 'dest-dali.svg';
  data.cityCode = (city) => data.cityCodes[city] || 'CITY';
})();
