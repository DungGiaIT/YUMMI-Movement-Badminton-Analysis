export const api = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
export type Pair = [number, number];
export type Mark = {
  time: number;
  pixel: Pair;
  opponent_hit: number | null;
  outcome: string;
};
export type Player = "A" | "B";
export type Config = {
  other_hits?: number[];
  other_responses?: { hit: number; onset: number | null; end: number }[];
  recording?: string;
  responses?: { hit: number; onset: number | null; end: number }[];
  day: string;
  side: "near" | "far";
  corners: Pair[];
  switches: number[];
  rallies: Pair[] | null;
  hits: number[];
  landings: Mark[];
  base: Pair;
  radius: number;
};
export type Metrics = {
  distance_m: number | null;
  valid_ratio: number | null;
  valid_s: number;
  speed_m_s: number | null;
  heat: number[][];
  left_pct: number | null;
  front_pct: number | null;
  coverage_pct: number | null;
};
export type Summary = Metrics & {
  player?: Player;
  reaction_s?: number | null;
  players?: Record<Player, Summary>;
  models?: Record<string, string | null>;
  tracking?: Record<"near" | "far", number>;
  measurement_version?: string;
  unassigned_responses?: number;
  m_per_min: number | null;
  active_s: number;
  rally_count: number;
  avg_rally_s: number | null;
  return_s: number | null;
  return_count: number;
  shuttle_ratio: number;
  buckets: Record<string, { n: number; m_per_min: number | null }>;
};
export type Analysis = {
  state: string;
  progress: number;
  settings: Config;
  summary: Summary | null;
  version: string | null;
  stale: boolean;
};
export type Clip = {
  title?: string;
  id: string;
  name: string;
  created_at: string;
  width: number;
  height: number;
  fps: number;
  duration_s: number;
  codec: string;
  status: "uploaded" | "queued" | "running" | "failed" | "complete";
  analysis: Analysis | null;
};
export type User = {
  hand?: "left" | "right" | "unset";
  name: string;
  email: string;
};
export const active = (a: Analysis | null) =>
  !!a && ["queued", "shuttle", "players", "report", "render"].includes(a.state);
export const phases: Record<string, string> = {
  queued: "Đang chờ",
  shuttle: "Theo dõi cầu",
  players: "Theo dõi hai người",
  report: "Đo di chuyển",
  render: "Xuất video",
  done: "Có báo cáo",
  failed: "Lỗi xử lý",
  cancelled: "Đã hủy",
};
export const fmt = (x: number | null | undefined, d = 2) =>
  x == null ? "—" : x.toFixed(d);
export async function request(path: string, opts?: RequestInit) {
  const r = await fetch(api + path, {
    ...opts,
    credentials: "include",
    cache: "no-store",
  });
  if (!r.ok) {
    if (r.status === 401 && !path.startsWith("/auth/"))
      window.dispatchEvent(new Event("signedout"));
    const messages: Record<number, string> = {
      401: "Hãy kiểm tra email, mật khẩu hoặc đăng nhập lại.",
      404: "Không tìm thấy video hoặc kết quả.",
      409: path.startsWith("/auth/")
        ? "Email đã được đăng ký."
        : "Video đang xử lý hoặc đã được gửi.",
      413: "Tệp vượt giới hạn dung lượng.",
      415: "Chọn video MP4, MOV, AVI hoặc MKV.",
      422: path.endsWith("/analysis")
        ? "Kiểm tra thứ tự góc sân, các mốc pha và thời gian chạm cầu."
        : path.startsWith("/auth/")
          ? "Kiểm tra email, tên và mật khẩu (ít nhất 8 ký tự)."
          : "Kiểm tra độ phân giải, hướng quay, FPS và thời lượng.",
      503: "Hàng đợi chưa sẵn sàng.",
    };
    throw Error(messages[r.status] || "Yêu cầu thất bại.");
  }
  return r.json();
}
export const post = (path: string, data: unknown) =>
  request(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
