/* 拾行 AI — 产品数据与本地状态：灵感、地点、成员偏好、方案、讲解与行程变更。 */
(() => {
  'use strict';

  const SX = window.SX;
  const U = SX.utils;
  const room = JSON.parse(sessionStorage.getItem('sx.room') || 'null');
  const KEY = room ? 'sx.' + room.code + room.seat : 'shixing_studio_v1';

  const PLACES = [
    {
      id: 'renmin',
      name: '人民公园 · 鹤鸣茶社',
      city: '成都',
      category: '休闲',
      tags: ['茶馆', '采耳', '本地生活'],
      pos: { x: 27, y: 56 },
      kind: 'spot',
      open: '06:30–22:00',
      ticket: 0,
      duration: '1.5 小时',
      source: { type: '小红书', label: '在成都当一天闲人', date: '11-18' },
      confidence: 92,
      verify: false,
      note: '竹椅一摆，盖碗茶一泡，成都的下午就从这里开始。',
      history: '鹤鸣茶社开在人民公园的湖边，已经有一百多年，是成都人最早的公共茶馆之一。',
      story: '抗战时期这里是文人聚会的地方，如今更多是本地人打牌、摆龙门阵的日常。',
      photo: '下午三点的侧光最适合拍竹椅和盖碗，茶社木窗可以做前景。',
      food: '出门左转就是钟水饺和甜水面，人均二十块能吃饱。',
      interests: ['美食', '摄影', '自然'],
    },
    {
      id: 'wuhou',
      name: '武侯祠',
      city: '成都',
      category: '人文',
      tags: ['三国', '红墙', '园林'],
      pos: { x: 39, y: 70 },
      kind: 'spot',
      open: '08:00–18:00',
      ticket: 50,
      duration: '2 小时',
      source: { type: '抖音', label: '红墙竹影怎么拍', date: '11-20' },
      confidence: 96,
      verify: false,
      note: '红墙夹道那一段值得多留二十分钟。',
      history: '武侯祠是中国唯一一座君臣合祀祠庙，纪念刘备与诸葛亮，现存建筑为清康熙年间重建。',
      story: '祠内《出师表》石刻前总有人站着读很久，那是清代学者为了激励后人刻下的。',
      photo: '红墙夹道早上八点半人最少，逆光拍竹影效果最好。',
      food: '隔壁锦里的小吃偏游客价，想吃本地味道可以往南走两条街。',
      interests: ['历史', '建筑', '摄影'],
    },
    {
      id: 'jinli',
      name: '锦里古街',
      city: '成都',
      category: '人文',
      tags: ['小吃', '夜景', '人流'],
      pos: { x: 34, y: 78 },
      kind: 'spot',
      open: '全天',
      ticket: 0,
      duration: '1.5 小时',
      source: { type: '小红书', label: '锦里夜景避坑指南', date: '11-12' },
      confidence: 78,
      verify: true,
      note: '晚上七点后灯亮起来更上镜，人也最多。',
      history: '锦里是仿古商业街，依托武侯祠重建，名字取自成都的别称“锦官城”。',
      story: '街口那盏大红灯笼是拍照最多的地方，但巷子深处的小吃摊更便宜。',
      photo: '灯会期间从桥面往街里拍，能把灯笼串进画面。',
      food: '三大炮、糖油果子适合尝个新鲜，正经吃饭建议另找地方。',
      interests: ['摄影', '美食'],
    },
    {
      id: 'kuanzhai',
      name: '宽窄巷子',
      city: '成都',
      category: '人文',
      tags: ['街巷', '咖啡', '文创'],
      pos: { x: 23, y: 42 },
      kind: 'spot',
      open: '全天',
      ticket: 0,
      duration: '2 小时',
      source: { type: '朋友推荐', label: '巷子里的咖啡店', date: '11-21' },
      confidence: 88,
      verify: false,
      note: '宽巷子看建筑，窄巷子喝咖啡，井巷子人最少。',
      history: '宽窄巷子由清代少城的兵营胡同演变而来，是成都保留较完整的旧城街区。',
      story: '井巷子的砖墙上有老成都照片，很多人路过会错过。',
      photo: '青砖门头配一杯咖啡，是这里最稳的拍照组合。',
      food: '巷子口的蛋烘糕三块钱一个，甜口更好吃。',
      interests: ['摄影', '建筑', '美食'],
    },
    {
      id: 'panda',
      name: '大熊猫繁育研究基地',
      city: '成都',
      category: '自然',
      tags: ['熊猫', '早起', '户外'],
      pos: { x: 68, y: 18 },
      kind: 'spot',
      open: '07:30–18:00',
      ticket: 55,
      duration: '4 小时',
      source: { type: '官方', label: '开园时间与预约', date: '11-10' },
      confidence: 99,
      verify: false,
      note: '七点半开园，早到一小时能少排很多队。',
      history: '基地建于 1987 年，最初只救助了六只大熊猫，现在是全球最大的圈养繁育种群之一。',
      story: '月亮产房的熊猫幼崽只在上午活跃，十点以后基本都在睡觉。',
      photo: '带长焦，隔着玻璃拍容易反光，室外活动场更好出片。',
      food: '园区里只有简餐，建议出来再吃。',
      interests: ['自然', '摄影'],
    },
    {
      id: 'qingcheng',
      name: '青城山',
      city: '成都',
      category: '自然',
      tags: ['爬山', '道观', '户外'],
      pos: { x: 88, y: 10 },
      kind: 'spot',
      open: '08:00–17:30',
      ticket: 80,
      duration: '5 小时',
      source: { type: '小红书', label: '青城山前山半日路线', date: '11-05' },
      confidence: 84,
      verify: true,
      note: '前山看道观，后山看水，体力一般选前山。',
      history: '青城山是中国道教发源地之一，张道陵曾在此结茅传道。',
      story: '上清宫的石阶有一千多级，当地人习惯清晨上山，中午前下山。',
      photo: '雨后云雾从山门往上涌，是最好看的时候。',
      food: '山脚的豆花饭比山上实惠，下山再吃。',
      interests: ['自然', '历史'],
    },
    {
      id: 'dongjiao',
      name: '东郊记忆',
      city: '成都',
      category: '娱乐',
      tags: ['工业风', '展览', 'Live'],
      pos: { x: 74, y: 50 },
      kind: 'spot',
      open: '10:00–22:00',
      ticket: 0,
      duration: '2 小时',
      source: { type: '抖音', label: '旧厂房怎么拍', date: '11-16' },
      confidence: 90,
      verify: false,
      note: '旧厂房改的园区，傍晚灯亮起来最好看。',
      history: '这里原是国营红光电子管厂，保留了大量苏式厂房和烟囱。',
      story: '周末常有乐队在小舞台演出，门票不贵。',
      photo: '红砖墙配铁架走廊，适合拍人像；晚上七点后有灯光。',
      food: '园区里的咖啡和简餐偏贵，可以在附近吃。',
      interests: ['摄影', '娱乐'],
    },
    {
      id: 'jiuyan',
      name: '九眼桥',
      city: '成都',
      category: '娱乐',
      tags: ['夜景', '酒吧', '河边'],
      pos: { x: 56, y: 74 },
      kind: 'spot',
      open: '18:00–02:00',
      ticket: 0,
      duration: '2 小时',
      source: { type: '朋友推荐', label: '河边喝一杯', date: '11-19' },
      confidence: 82,
      verify: false,
      note: '晚上沿河走一段，比坐在店里更有意思。',
      history: '九眼桥始建于明代，是成都老城南的水码头，如今是夜生活聚集地。',
      story: '桥下的合江亭是府河与南河交汇处，老成都人叫它“两江交汇”。',
      photo: '从对岸拍桥的倒影，需要带三脚架。',
      food: '桥头的烧烤摊到凌晨都开着。',
      interests: ['娱乐', '摄影', '美食'],
    },
    {
      id: 'yulin',
      name: '玉林路小酒馆',
      city: '成都',
      category: '娱乐',
      tags: ['音乐', '小酒馆', '街巷'],
      pos: { x: 42, y: 52 },
      kind: 'spot',
      open: '15:00–02:00',
      ticket: 0,
      duration: '1.5 小时',
      source: { type: '小红书', label: '玉林路的夜晚', date: '11-14' },
      confidence: 86,
      verify: false,
      note: '街边小店比主路有意思，适合晚上随便走走。',
      history: '玉林是成都的老居民区，因为一首歌被更多人知道。',
      story: '巷子里的苍蝇馆子大多开了十几年，老板认得熟客。',
      photo: '霓虹灯牌和旧居民楼是这里的标志。',
      food: '串串和冒菜是这一带的日常。',
      interests: ['娱乐', '美食', '摄影'],
    },
    {
      id: 'museum',
      name: '四川博物院',
      city: '成都',
      category: '人文',
      tags: ['文物', '室内', '免费'],
      pos: { x: 31, y: 64 },
      kind: 'spot',
      open: '09:00–17:00（周一闭馆）',
      ticket: 0,
      duration: '2 小时',
      source: { type: '官方', label: '常设展与预约', date: '11-08' },
      confidence: 97,
      verify: false,
      note: '下雨天的备选，张大千书画馆值得看。',
      history: '四川博物院始建于 1941 年，是西南地区最大的综合性博物馆。',
      story: '汉代画像砖展厅里能看到两千年前的成都生活。',
      photo: '馆内光线弱，建议带大光圈镜头。',
      food: '馆内有咖啡厅，周边吃饭要走一段。',
      interests: ['历史', '建筑'],
    },
    {
      id: 'jianshe',
      name: '建设巷小吃街',
      city: '成都',
      category: '美食',
      tags: ['小吃', '夜宵', '排队'],
      pos: { x: 72, y: 38 },
      kind: 'food',
      open: '11:00–23:00',
      ticket: 0,
      duration: '1 小时',
      source: { type: '抖音', label: '建设巷必吃清单', date: '11-22' },
      confidence: 75,
      verify: true,
      note: '下午四点后出摊最全，排队比味道更考验人。',
      history: '建设巷在电子科大附近，最早是学生宵夜一条街。',
      story: '巷口的钵钵鸡开了二十多年，下午三点才开门。',
      photo: '小吃摊的烟火气适合随手拍。',
      food: '钵钵鸡、蛋烘糕、烤脑花，一样来一点。',
      interests: ['美食'],
    },
  ];

  const MEMBERS = [
    {
      id: 'm1',
      name: '林之遥',
      initial: '遥',
      color: 'amber',
      role: '创建者',
      interests: ['美食', '摄影'],
      budget: 1200,
      pace: '均衡型',
      transport: '地铁',
      must: ['人民公园 · 鹤鸣茶社'],
      avoid: ['爬山'],
    },
    {
      id: 'm2',
      name: '陈屿',
      initial: '屿',
      color: 'teal',
      role: '成员',
      interests: ['历史', '建筑'],
      budget: 1500,
      pace: '紧凑型',
      transport: '公交',
      must: ['武侯祠'],
      avoid: ['排队'],
    },
    {
      id: 'm3',
      name: '苏满',
      initial: '满',
      color: 'rose',
      role: '成员',
      interests: ['摄影', '美食'],
      budget: 800,
      pace: '轻松型',
      transport: '步行',
      must: ['东郊记忆'],
      avoid: ['早起'],
    },
    {
      id: 'm4',
      name: '周野',
      initial: '野',
      color: 'ghost',
      role: '成员',
      interests: ['美食', '娱乐'],
      budget: 600,
      pace: '均衡型',
      transport: '打车',
      must: ['九眼桥'],
      avoid: ['门票贵'],
    },
  ];

  const INTERESTS = ['美食', '历史', '自然', '摄影', '娱乐', '建筑'];
  const PACES = ['轻松型', '均衡型', '紧凑型'];
  const TRANSPORTS = ['步行', '地铁', '公交', '打车'];

  const PROPOSALS = [
    {
      id: 'p1',
      name: '经济优先',
      tag: 'BUDGET FIRST',
      desc: '少打车、少门票，把预算压到最低，步行和地铁为主。',
      budget: 520,
      days: 2,
      spots: 8,
      transit: 46,
      satisfaction: 76,
      picks: ['人民公园 · 鹤鸣茶社', '宽窄巷子', '四川博物院', '东郊记忆', '玉林路小酒馆'],
    },
    {
      id: 'p2',
      name: '满意度优先',
      tag: 'BALANCED',
      desc: '照顾到每个人的必去地点，整体满意度最高，节奏均衡。',
      budget: 680,
      days: 2,
      spots: 9,
      transit: 72,
      satisfaction: 89,
      picks: ['人民公园 · 鹤鸣茶社', '武侯祠', '宽窄巷子', '东郊记忆', '九眼桥', '建设巷小吃街'],
    },
    {
      id: 'p3',
      name: '体验丰富',
      tag: 'EXPERIENCE',
      desc: '多留一个自然景点和一次夜景，行程更满，预算和体力要求更高。',
      budget: 860,
      days: 2,
      spots: 11,
      transit: 95,
      satisfaction: 93,
      picks: ['大熊猫繁育研究基地', '武侯祠', '宽窄巷子', '东郊记忆', '九眼桥', '青城山'],
    },
  ];

  const EVENTS = [
    {
      id: 'rain',
      label: '下雨了',
      desc: '户外行程没法走，需要换成室内',
      impacts: [
        { time: '14:00', title: '青城山', text: '山区雨天路滑，建议改为室内备选。', kind: '替换' },
        { time: '19:30', title: '九眼桥夜走', text: '河边风大，改成附近的室内 Live。', kind: '替换' },
      ],
      swap: { from: '青城山', to: '四川博物院' },
    },
    {
      id: 'delay',
      label: '交通延误',
      desc: '高铁晚点，下午的安排整体推后',
      impacts: [
        { time: '12:30', title: '抵达成都东', text: '晚点 1 小时 20 分，午饭顺延。', kind: '顺延' },
        { time: '15:00', title: '人民公园', text: '压缩到 1 小时，茶社照常。', kind: '压缩' },
      ],
      swap: { from: '明婷饭店', to: '车站附近的冒菜' },
    },
    {
      id: 'closed',
      label: '景点临时关闭',
      desc: '目的地临时闭馆，需要替代地点',
      impacts: [
        { time: '09:00', title: '四川博物院', text: '临时闭馆，换成同片区的文化点位。', kind: '替换' },
        { time: '11:00', title: '午饭', text: '就近解决，不影响下午。', kind: '保持' },
      ],
      swap: { from: '四川博物院', to: '宽窄巷子' },
    },
    {
      id: 'change',
      label: '有人想改主意',
      desc: '成员临时提出想去的点',
      impacts: [
        { time: '16:00', title: '东郊记忆', text: '苏满想去看展，把这段延长 1 小时。', kind: '延长' },
        { time: '18:30', title: '晚饭', text: '顺延半小时，餐厅可改签到 19:00。', kind: '顺延' },
      ],
      swap: { from: '玉林路小酒馆', to: '东郊记忆展览' },
    },
    {
      id: 'tired',
      label: '体力不足',
      desc: '走了一天走不动了，减少步行',
      impacts: [
        { time: '17:00', title: '宽窄巷子', text: '去掉步行段，改成打车直达。', kind: '压缩' },
        { time: '20:00', title: '夜宵', text: '改到住处附近，早点回去。', kind: '替换' },
      ],
      swap: { from: '建设巷小吃街', to: '住处附近的串串' },
    },
  ];

  const DEFAULT_STATE = {
    ideas: [],
    marks: {},
    votes: {},
    prefs: {},
    chosen: 'p2',
    applied: [],
  };

  const state = () => {
    const saved = U.storage.get(KEY, null);
    return Object.assign({}, DEFAULT_STATE, saved && typeof saved === 'object' ? saved : {});
  };

  const save = (next) => {
    if (room && JSON.stringify([state().prefs,state().ballots]) !== JSON.stringify([next.prefs,next.ballots])) {
      sessionStorage.setItem('sx.dirty','1');
      window.dispatchEvent(new Event('sxdirty'));
    }
    U.storage.set(KEY, next);
    return next;
  };

  const patch = (changes) => save(Object.assign(state(), changes));

  const place = (id) => PLACES.find((item) => item.id === id) || null;

  const memberPrefs = (member) => {
    const saved = state().prefs[member.id] || {};
    return Object.assign({}, {
      interests: member.interests.slice(),
      budget: member.budget,
      pace: member.pace,
      transport: member.transport,
      must: member.must.slice(),
      excluded: [],
      avoid: member.avoid.slice(),
    }, saved);
  };

  const analysis = () => {
    const prefs = MEMBERS.map((member) => ({ member, pref: memberPrefs(member) }));
    const rows = [];

    const interestCount = {};
    prefs.forEach(({ pref }) => pref.interests.forEach((item) => {
      interestCount[item] = (interestCount[item] || 0) + 1;
    }));
    const common = Object.entries(interestCount).filter(([, count]) => count >= 3).map(([item]) => item);
    const minority = Object.entries(interestCount).filter(([, count]) => count === 1).map(([item]) => item);

    if (common.length) {
      rows.push({ type: 'common', title: '共同兴趣', text: `${common.join('、')} 是大多数人的选择，优先安排。` });
    }
    if (minority.length) {
      rows.push({ type: 'minority', title: '少数偏好', text: `${minority.join('、')} 只有一位成员提到，可以保留一个位置。` });
    }

    const avoid = prefs.filter(({ pref }) => pref.avoid.includes('爬山')).map(({ member }) => member.name);
    if (avoid.length) {
      rows.push({ type: 'conflict', title: '需求冲突', text: `${avoid.join('、')} 不想爬山，青城山需要单独确认或换成室内备选。`, warn: true });
    }

    const musts = [...new Set(prefs.flatMap(({ pref }) => pref.must))];
    for (const conflict of decisions().conflicts) {
      rows.push({type: 'conflict', warn: true, title: '需要协商', text: conflict});
    }
    rows.push({ type: 'must', title: '必去地点', text: `共 ${musts.length} 个必去点：${musts.join('、')}。` });

    const budgets = prefs.map(({ member, pref }) => ({ name: member.name, value: Number(pref.budget) || 0 }));
    const lowest = budgets.sort((a, b) => a.value - b.value)[0];
    rows.push({
      type: 'budget',
      title: '预算约束',
      text: `${lowest.name} 的预算最低（¥${lowest.value}），人均方案需要控制在 ¥${Math.round(lowest.value / 2)} 以内。`,
      warn: lowest.value < 800,
    });

    return rows;
  };

  // 兼容旧版本的单人投票，按第一位成员读取。新投票按成员隔离。
  const ballots = (snapshot, memberId) => snapshot.ballots?.[memberId] ??
    (memberId === MEMBERS[0].id ? snapshot.votes : {});
  const vote = (placeId, value, memberId = MEMBERS[0].id) => {
    const next = state();
    const choices = {...ballots(next, memberId)};
    if (choices[placeId] === value) delete choices[placeId];
    else choices[placeId] = value;
    patch({ballots: {...next.ballots, [memberId]: choices},
      ...(memberId === MEMBERS[0].id ? {votes: choices} : {})});
    return choices;
  };

  const support = (placeId, memberId = MEMBERS[0].id) => {
    const next = state();
    const counts = {like: 0, must: 0, hold: 0, no: 0};
    for (const member of MEMBERS) {
      const choice = ballots(next, member.id)[placeId];
      if (Object.hasOwn(counts, choice)) counts[choice]++;
    }
    const mine = ballots(next, memberId)[placeId];
    const total = counts.like + counts.must + counts.hold + counts.no;
    const score = total ? Math.round(((counts.like + counts.must * 2) / (total * 2)) * 100) : 0;
    return { counts, mine, score, total };
  };

  const decisions = () => {
    const snapshot = state();
    const people = MEMBERS.map(m => ({name: m.name, pref: memberPrefs(m), votes: ballots(snapshot, m.id)}));
    const required = [], excluded = [], conflicts = [];
    for (const {name, id} of PLACES) {
      const yes = [], no = [];
      for (const person of people) {
        const {pref, votes} = person;
        if (pref.must.includes(name)) yes.push(person.name + '（偏好）');
        if (votes[id] === 'must') yes.push(person.name + '（投票）');
        if (pref.excluded.includes(name)) no.push(person.name + '（偏好）');
        if (votes[id] === 'no') no.push(person.name + '（投票）');
      }
      if (yes.length) required.push(id);
      if (no.length) excluded.push(id);
      if (yes.length && no.length) conflicts.push(name + ' · 必去 ' + yes.join('、') + ' · 排除 ' + no.join('、'));
    }
    return {required, excluded, conflicts};
  };

  const mark = (placeId, value) => {
    const next = state();
    const marks = Object.assign({}, next.marks);
    if (marks[placeId] === value) delete marks[placeId];
    else marks[placeId] = value;
    patch({ marks });
    return marks;
  };

  const setPref = (memberId, key, value) => {
    const next = state();
    const prefs = Object.assign({}, next.prefs);
    prefs[memberId] = Object.assign({}, prefs[memberId] || {}, { [key]: value });
    patch({ prefs });
    return prefs;
  };

  const addIdeas = (list) => {
    const next = state();
    const byPlace = new Map();
    for (const item of [...list, ...next.ideas]) {
      if (!byPlace.has(item.placeId)) byPlace.set(item.placeId, {...item, sources: []});
      const saved = byPlace.get(item.placeId);
      for (const source of item.sources || [item.source]) {
        if (!saved.sources.some(s => s.label === source.label && s.type === source.type)) saved.sources.push(source);
      }
    }
    const ideas = [...byPlace.values()];
    patch({ ideas });
    return ideas;
  };

  const removeIdea = (id) => {
    const next = state();
    patch({ ideas: next.ideas.filter((item) => item.id !== id) });
  };

  const narration = (placeId, mode, interest) => {
    const item = place(placeId) || PLACES[0];
    const focus = item.interests.includes(interest) ? interest : item.interests[0];
    const shortLine = {
      '历史': item.history,
      '建筑': `${item.name}的空间和材料细节值得慢看。${item.history}`,
      '摄影': item.photo,
      '美食': item.food,
      '自然': `${item.name}的自然环境是这条路线里最开阔的一段。`,
      '娱乐': `${item.name}的夜晚比白天更热闹。`,
    }[focus] || item.history;

    const base = [
      { lead: `${item.name} · ${item.category}`, text: shortLine },
      { lead: '值得停一下', text: item.story },
    ];

    if (mode === 'standard') {
      base.push({ lead: '实用提示', text: `开放时间 ${item.open}，门票 ${item.ticket ? `¥${item.ticket}` : '免费'}，建议停留 ${item.duration}。${item.note}` });
    }
    if (mode === 'deep') {
      base.push({ lead: '拍摄与路线', text: `${item.photo} ${item.food}` });
      base.push({ lead: '和前后行程的关系', text: `这一段安排在 ${item.kind === 'food' ? '饭点前后' : '上午或傍晚'}最合适，和相邻的 ${PLACES[(PLACES.findIndex((p) => p.id === item.id) + 1) % PLACES.length].name} 可以连成半天的路线。` });
    }
    return { item, focus, paragraphs: mode === 'short' ? base.slice(0, 1) : base };
  };

  const ANSWERS = {
    history: (item) => `${item.name}：${item.history} ${item.story}`,
    best: (item) => `最值得看的是${item.tags[0]}，${item.note}`,
    nearby: (item) => `附近可以顺路去 ${PLACES.filter((p) => p.id !== item.id).slice(0, 2).map((p) => p.name).join('、')}，步行或一站地铁。`,
    story: (item) => item.story,
  };

  const answer = (placeId, kind) => {
    const item = place(placeId) || PLACES[0];
    return (ANSWERS[kind] || ANSWERS.history)(item);
  };

  SX.studio = {
    PLACES,
    room, MEMBERS,
    PROPOSALS,
    EVENTS,
    INTERESTS,
    PACES,
    TRANSPORTS,
    place,
    state,
    save,
    patch,
    memberPrefs,
    analysis,
    support,
    decisions,
    vote,
    mark,
    setPref,
    addIdeas,
    removeIdea,
    narration,
    answer,
  };
})();
