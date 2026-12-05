// All schedule text lives here, keyed by the language folder used in the URL.
// `code` is the standard language code, used to format dates.

const en = {
  code: "en",
  timeZone: "Time zone", local: "Local", utc: "UTC", custom: "Custom",
  team: "Team", player: "Player", time: "Time", countdown: "Countdown", stream: "Stream", status: "Status",
  live: "Live", upcoming: "Upcoming", done: "Done",
  watchOn: "Watch on {platform}",
  inDays: "in {d}d {h}h", inHours: "in {h}h {m}m", inMinutes: "in {m}m",
  startedHours: "started {h}h {m}m ago", startedMinutes: "started {m}m ago",
};

export type Strings = typeof en;

const cn: Strings = {
  code: "zh-CN",
  timeZone: "时区", local: "本地", utc: "UTC", custom: "自定义",
  team: "队伍", player: "选手", time: "时间", countdown: "倒计时", stream: "直播", status: "状态",
  live: "直播中", upcoming: "即将开始", done: "已结束",
  watchOn: "在 {platform} 观看",
  inDays: "{d}天{h}小时后", inHours: "{h}小时{m}分钟后", inMinutes: "{m}分钟后",
  startedHours: "{h}小时{m}分钟前开始", startedMinutes: "{m}分钟前开始",
};

const tw: Strings = {
  code: "zh-TW",
  timeZone: "時區", local: "本地", utc: "UTC", custom: "自訂",
  team: "隊伍", player: "選手", time: "時間", countdown: "倒數", stream: "直播", status: "狀態",
  live: "直播中", upcoming: "即將開始", done: "已結束",
  watchOn: "在 {platform} 觀看",
  inDays: "{d}天{h}小時後", inHours: "{h}小時{m}分鐘後", inMinutes: "{m}分鐘後",
  startedHours: "{h}小時{m}分鐘前開始", startedMinutes: "{m}分鐘前開始",
};

const jp: Strings = {
  code: "ja",
  timeZone: "タイムゾーン", local: "現地", utc: "UTC", custom: "指定",
  team: "チーム", player: "プレイヤー", time: "時間", countdown: "カウントダウン", stream: "配信", status: "状況",
  live: "配信中", upcoming: "予定", done: "終了",
  watchOn: "{platform}で視聴",
  inDays: "あと{d}日{h}時間", inHours: "あと{h}時間{m}分", inMinutes: "あと{m}分",
  startedHours: "{h}時間{m}分前に開始", startedMinutes: "{m}分前に開始",
};

const kr: Strings = {
  code: "ko",
  timeZone: "시간대", local: "현지", utc: "UTC", custom: "직접 선택",
  team: "팀", player: "선수", time: "시간", countdown: "남은 시간", stream: "방송", status: "상태",
  live: "진행 중", upcoming: "예정", done: "종료",
  watchOn: "{platform}에서 보기",
  inDays: "{d}일 {h}시간 후", inHours: "{h}시간 {m}분 후", inMinutes: "{m}분 후",
  startedHours: "{h}시간 {m}분 전 시작", startedMinutes: "{m}분 전 시작",
};

const vn: Strings = {
  code: "vi",
  timeZone: "Múi giờ", local: "Địa phương", utc: "UTC", custom: "Tùy chọn",
  team: "Đội", player: "Người chơi", time: "Thời gian", countdown: "Đếm ngược", stream: "Phát trực tiếp", status: "Trạng thái",
  live: "Trực tiếp", upcoming: "Sắp diễn ra", done: "Đã kết thúc",
  watchOn: "Xem trên {platform}",
  inDays: "còn {d} ngày {h} giờ", inHours: "còn {h} giờ {m} phút", inMinutes: "còn {m} phút",
  startedHours: "bắt đầu {h} giờ {m} phút trước", startedMinutes: "bắt đầu {m} phút trước",
};

export const STRINGS = { cn, en, jp, kr, tw, vn };
export type Locale = keyof typeof STRINGS;

// Picks the first URL segment that is a supported language, e.g. /events/jp/... -> "jp"
export function getLocale(pathname: string, override?: string): Locale {
  const segments = override ? [override] : pathname.split("/");
  const match = segments.find((s) => Object.hasOwn(STRINGS, s));
  return (match as Locale) ?? "en";
}