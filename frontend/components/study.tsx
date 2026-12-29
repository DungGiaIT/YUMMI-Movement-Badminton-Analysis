"use client";
import { useRef, useState, useEffect } from "react";
import { MatchView, Processing } from "./match-view";
import { Player } from "@/lib/api";
import { ArrowLeft } from "lucide-react";
import { Button } from "./ui/button";
import {
  Clip,
  Config,
  Pair,
  Metrics,
  Summary,
  Mark,
  active,
  api,
  post,
  request,
  phases,
  fmt,
} from "@/lib/api";

export type Rally = Metrics & {
  start: number;
  end: number;
  path: ([number, number, number] | null)[];
  returns: { hit: number; return_s: number }[];
};
type Candidate = {
  kind: string;
  frame: number;
  time: number;
  pixel?: Pair;
  zone?: string;
  score: number;
  fallback?: boolean;
};
type Evidence = Mark & {
  side: "far" | "near";
  foot_m?: Pair;
  start_foot_m?: Pair;
  gap_m: number | null;
  available_s: number | null;
  start_gap_m: number | null;
  closing_m: number | null;
  projected_m: Pair;
  zone: string;
  interpolated: boolean;
};
type Observation = {
 directness_pct:number|null;
  own_hit_s?: number;
  base: "already_inside" | "returned" | "outside" | "unknown";
  opponent_s: number;
  until_s: number;
  reaction_s: number | null;
  base_gap_m?: number | null;
};
export type Report = {
  players?: Record<
    Player,
    {
      summary: Summary;
      rallies: Rally[];
      evidence: Observation[];
      tracking: { missing_intervals: Pair[] };
    }
  >;
  experimental_ranges?: Pair[];
  evidence?: {
    opponent_s: number;
    own_hit_s?: number;
    until_s: number;
    reaction_s: number | null;
    base_gap_m?: number | null;
    directness_pct: number | null;
    base: "already_inside" | "returned" | "outside" | "unknown";
  }[];
  tracking?: Record<
    "near" | "far",
    { observed_ratio: number; missing_intervals: Pair[] }
  >;
  config: Config;
  summary: Summary;
  events: Candidate[];
  gaps?: Pair[];
  rallies: Rally[];
  landings: Evidence[];
  weights?: string;
};

function LandingMap({ m }: { m: Evidence }) {
  const [x, y] = m.projected_m;
  if (!m.foot_m) return null;
  const [u, v] = m.foot_m;
  return (
    <figure className="flex gap-4 items-center">
      <svg
        width="122"
        viewBox="-0.5 -0.5 6.18 14.4"
        aria-label="Điểm rơi và vị trí chân theo góc máy"
      >
        <rect
          width="5.18"
          height="13.4"
          fill="#0c2c4c"
          stroke="white"
          strokeWidth=".05"
        />
        <path
          d="M0 6.7H5.18 M0 4.72H5.18 M0 8.68H5.18 M2.59 0V4.72 M2.59 8.68V13.4"
          stroke="white"
          strokeWidth=".04"
        />
        <path
          d={`M${u} ${v}L${x} ${y}`}
          stroke="#ff687b"
          strokeDasharray=".14 .08"
          strokeWidth=".05"
        />
        {m.start_foot_m && (
          <circle
            cx={m.start_foot_m[0]}
            cy={m.start_foot_m[1]}
            r=".17"
            stroke="white"
            strokeWidth=".07"
            fill="none"
          />
        )}
        <circle cx={u} cy={v} r=".15" fill="#bbf344" />
        <circle cx={x} cy={y} r=".16" fill="#ff687b" />
      </svg>
      <figcaption>
        Đỏ là điểm rơi. Xanh là vị trí chân khi cầu chạm sàn.{" "}
        {m.start_foot_m && "Vòng trắng là vị trí chân khi đối thủ đánh."} Sơ đồ
        theo góc máy.
      </figcaption>
    </figure>
  );
}

function MapView({ metric, path }: { metric: Metrics; path?: Rally["path"] }) {
  const peak = Math.max(0.001, ...metric.heat.flat());
  return (
    <div className="maps">
      <svg
        viewBox="0 0 259 335"
        aria-label="Bản đồ thời gian và quỹ đạo trên nửa sân"
      >
        <rect width="259" height="335" fill="#0c2c4c" />
        {metric.heat.map((row, i) =>
          row.map((v, j) => (
            <rect
              key={i + "-" + j}
              x={j * 64.75}
              y={(i * 335) / 6}
              width="64.75"
              height={335 / 6}
              fill="#bbf344"
              opacity={v / peak}
            >
              <title>{fmt(v)} s</title>
            </rect>
          )),
        )}
        <path
          d="M1 1H258V334H1Z M0 99H259 M129.5 99V335 M0 297H259"
          stroke="white"
          strokeWidth="2"
          fill="none"
        />
        {path && (
          <path
            d={path
              .map((p, i) =>
                p
                  ? (i && path[i - 1] ? "L" : "M") +
                    p[1] * 50 +
                    " " +
                    (p[2] - 6.7) * 50
                  : "",
              )
              .join(" ")}
            stroke="#ff8349"
            strokeWidth="2.7"
            fill="none"
          />
        )}
      </svg>
      <div>
        <h3>{fmt(metric.distance_m)} m</h3>
        <div>Tốc độ · {fmt(metric.speed_m_s)} m/s</div>
        <div>Thời gian đo · {fmt(metric.valid_s)} s</div>
        <div>
          Đo được ·{" "}
          {fmt(metric.valid_ratio == null ? null : metric.valid_ratio * 100, 1)}
          %
        </div>
        <div>Độ phủ · {fmt(metric.coverage_pct, 1)}%</div>
        <div>
          Trái / phải · {fmt(metric.left_pct, 1)} /{" "}
          {fmt(metric.left_pct == null ? null : 100 - metric.left_pct, 1)}%
        </div>
        <div>
          Trước / sau · {fmt(metric.front_pct, 1)} /{" "}
          {fmt(metric.front_pct == null ? null : 100 - metric.front_pct, 1)}%
        </div>
        <p>
          Lưới ở trên. Ô sáng hơn là nơi bạn ở lâu hơn. Chọn pha để xem đường đi
          màu cam. Độ phủ tính trên 24 ô trong sân.
        </p>
      </div>
    </div>
  );
}

export function Study({
  clip,
  coach,
  close,
  load,
}: {
  clip: Clip;
  coach: (p: Player) => void;
  close: () => void;
  load: () => Promise<void>;
}) {
  const a = clip.analysis,
    url = "/videos/" + clip.id,
    files = url + "/analysis/";
  const [cfg, set] = useState<Config>(
    () =>
      a?.settings ?? {
        day: clip.created_at.slice(0, 10),
        side: "near",
        corners: [],
        hits: [],
        rallies: null,
        landings: [],
        switches: [],
        radius: 0.75,
        base: [2.59, 10.05],
      },
  );
  const [report, setReport] = useState<Report | null>(null),
    [error, setError] = useState(""),
    [sending, send] = useState(false),
    [original, setOriginal] = useState(!a?.version),
    [mode, setMode] = useState<"court" | "contact" | "view">(
      a?.version ? "view" : "court",
    );
  const [current, now] = useState(0),
    [index, select] = useState(-1),
    [mark, edit] = useState<Mark | null>(null),
    [fail, failed] = useState(false);
  const video = useRef<HTMLVideoElement>(null),
    stop = useRef<number | null>(null),
    resume = useRef(Math.min(2, clip.duration_s * 0.3));
  const stage = active(a);
  const [player, choose] = useState<Player>("A"),
    [advanced, tweak] = useState(false);
  const owner = report?.summary.player ?? (cfg.side === "near" ? "A" : "B");
  const detail = report?.players?.[player];
  const hitKey = player === owner ? "hits" : "other_hits",
    responseKey = player === owner ? "responses" : "other_responses";
  const responses = cfg[responseKey] ?? [];
  const hitTimes = cfg[hitKey] ?? [];
  const moveTo = (start: number, end?: number) => {
    setMode("view");
    jump(start, end);
    video.current?.scrollIntoView({ block: "center" });
  };

  const [contact, setContact] = useState<number | null>(null),
    [onset, setOnset] = useState<number | null>(null);
  const update = (patch: Partial<Config>) =>
    set((old) => ({ ...old, ...patch }));
  const jump = (t: number, end?: number) => {
    const v = video.current;
    stop.current = end ?? null;
    now(t);
    if (!v) return;
    v.pause();
    v.currentTime = t;
    if (end != null) v.play().catch(() => setError("Không thể phát video."));
  };
  useEffect(() => {
    if (!a?.version) return;
    let active = true;
    request(files + "report.json")
      .then((r: Report) => {
        if (active) {
          setReport(r);
          choose(r.summary.player ?? (r.config.side === "near" ? "A" : "B"));
          tweak(!r.players);
          setContact(null);
          setOnset(null);
          select(-1);
          setMode("view");
          failed(false);
          edit(null);
          setOriginal(false);
          set(r.config);
        }
      })
      .catch(() => setError("Không mở được báo cáo."));
    return () => {
      active = false;
    };
  }, [files, a?.version]);
  async function run(cancel = false) {
    setError("");
    send(true);
    try {
      await post(url + (cancel ? "/cancel" : "/analysis"), cancel ? {} : cfg);
      await load();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      send(false);
    }
  }
  const ranges: Pair[] =
    cfg.rallies ?? report?.rallies.map((r) => [r.start, r.end]) ?? [];
  const rally = (detail?.rallies ?? report?.rallies)?.[index];
  const switchVideo = () => {
    resume.current = video.current?.currentTime || 0;
    failed(false);
    setOriginal(!original);
  };
  const stamps = (key: "hits" | "other_hits" | "switches", title: string) => (
    <div className="controls">
      <button
        onClick={() =>
          update({
            [key]: Array.from(new Set([...(cfg[key] ?? []), current])).sort(
              (x, y) => x - y,
            ),
          })
        }
      >
        + {title}
      </button>
      {(cfg[key] ?? []).map((t) => (
        <button
          key={t}
          onClick={() =>
            update({ [key]: (cfg[key] ?? []).filter((x) => x !== t) })
          }
        >
          {fmt(t)} s ×
        </button>
      ))}
    </div>
  );
  function setLanding(t: number, xy: Pair) {
    jump(t);
    video.current?.parentElement?.scrollIntoView({ block: "center" });
    setMode("contact");
    edit({ time: t, pixel: xy, opponent_hit: null, outcome: "uncertain" });
  }
  if (stage && a)
    return (
      <>
        <Processing clip={clip} a={a} close={close} cancel={() => run(true)} />
        {error && <p role="alert">{error}</p>}
      </>
    );
  return (
    <div className="study narrow">
      <div className="row">
        <button aria-label="Quay lại" onClick={close}>
          <ArrowLeft />
        </button>
        <h1>{report ? "Kết quả phân tích" : "Thiết lập sân"}</h1>
      </div>
      <b className="break-all">{clip.title || clip.name}</b>
      {!report && <b>Chọn 4 góc sân đơn</b>}
      <div
        className="screen"
        style={{
          aspectRatio: clip.width + "/" + clip.height,
          maxWidth: Math.min(1050, (540 * clip.width) / clip.height),
        }}
      >
        {fail ? (
          <img alt="Khung hình gốc" src={api + url + "/frame?t=" + current} />
        ) : (
          <video
            ref={video}
            playsInline
            controls
            preload="auto"
            src={
              api +
              (original || !a?.version
                ? url + "/original"
                : files + "tracked.mp4?v=" + a.version)
            }
            onError={() => failed(true)}
            onLoadedMetadata={(e) => {
              e.currentTarget.currentTime = resume.current;
              resume.current = 0;
            }}
            onTimeUpdate={(e) => {
              const v = e.currentTarget;
              now(v.currentTime);
              if (stop.current != null && v.currentTime >= stop.current) {
                const end = stop.current;
                stop.current = null;
                v.pause();
                v.currentTime = end;
              }
            }}
          />
        )}
        {mode !== "view" && (
          <svg
            viewBox={"0 0 " + clip.width + " " + clip.height}
            onClick={(e) => {
              const r = e.currentTarget.getBoundingClientRect(),
                p: Pair = [
                  Math.round(((e.clientX - r.left) / r.width) * clip.width),
                  Math.round(((e.clientY - r.top) / r.height) * clip.height),
                ];
              video.current?.pause();
              if (mode === "court" && cfg.corners.length < 4)
                update({ corners: [...cfg.corners, p] });
              if (mode === "contact")
                edit((prev) => ({
                  time: current,
                  pixel: p,
                  outcome: prev?.outcome ?? "uncertain",
                  opponent_hit: prev?.opponent_hit ?? null,
                }));
            }}
          >
            {mode === "court" && (
              <polygon
                points={cfg.corners.map((p) => p.join(",")).join(" ")}
                fill="#caf63324"
                stroke="#1572ff"
                strokeWidth="3"
              />
            )}
            {(mode === "court" ? cfg.corners : mark ? [mark.pixel] : []).map(
              ([x, y], k) => (
                <circle
                  key={k}
                  cx={x}
                  cy={y}
                  r={clip.width / 95}
                  stroke="white"
                  fill={mode === "court" ? "#cbff12" : "#ff5172"}
                  fillOpacity=".65"
                  strokeWidth="2"
                />
              ),
            )}
          </svg>
        )}
      </div>
      <div className="controls">
        <button onClick={() => jump(Math.max(0, current - 1 / clip.fps))}>
          −1 hình
        </button>
        <button
          onClick={() =>
            jump(Math.min(clip.duration_s - 0.001, current + 1 / clip.fps))
          }
        >
          +1 hình
        </button>
        <input
          type="range"
          aria-label="Thời gian"
          min="0"
          max={clip.duration_s}
          step={1 / clip.fps}
          value={current}
          onChange={(e) => jump(+e.target.value)}
        />
        <strong>{fmt(current, 3)} s</strong>
        <button
          onClick={() => {
            setMode("view");
            if (video.current?.paused) video.current.play();
            else video.current?.pause();
          }}
        >
          Phát / Dừng
        </button>
        <select
          aria-label="Tốc độ"
          onChange={(e) => {
            if (video.current) video.current.playbackRate = +e.target.value;
          }}
          defaultValue="1"
        >
          {[0.25, 0.5, 1, 1.5].map((n) => (
            <option key={n} value={n}>
              {n}×
            </option>
          ))}
        </select>
        {a?.version && (
          <button onClick={switchVideo}>
            {original ? "Xem đường cầu" : "Bản gốc"}
          </button>
        )}
      </div>
      {fail && (
        <p>
          Trình duyệt không phát được định dạng này. Kéo thanh thời gian để xem
          từng khung.
        </p>
      )}
      {report?.players && (
        <>
          <MatchView
            report={report}
            player={player}
            choose={(p) => {
              choose(p);
              setContact(null);
              setOnset(null);
            }}
            index={index}
            select={select}
            jump={moveTo}
            edit={() => {
              tweak(true);
              setTimeout(() => {
                const el = document.getElementById(
                  "edits",
                ) as HTMLDetailsElement;
                if (el) {
                  el.open = true;
                  el.scrollIntoView();
                }
              }, 60);
            }}
            coach={() => coach(player)}
          />
          <button onClick={() => tweak(!advanced)}>
            {advanced ? "Thu gọn" : "Chi tiết đường cầu, điểm rơi và chỉnh sửa"}
          </button>
        </>
      )}
      {report && !report.players && (
        <p className="hint">
          Báo cáo cũ chưa có nhãn A/B. Lưu và tính lại để cập nhật.
        </p>
      )}
      {error && <p role="alert">{error}</p>}
      {a?.state === "failed" && (
        <p role="alert">Xử lý thất bại. Kiểm tra tệp và thử lại.</p>
      )}
      {(!report || advanced) && (
        <>
          {mode === "court" && (
            <div className="tip">
              Chọn khung thấy toàn sân. Bấm bốn góc biên đơn theo thứ tự{" "}
              <b>trái xa → phải xa → phải gần → trái gần</b>. Đã chọn{" "}
              {cfg.corners.length}/4.
            </div>
          )}
          <div className="controls">
            <button
              onClick={() => {
                setMode("court");
                edit(null);
                update({ corners: [] });
              }}
            >
              Chọn lại sân
            </button>
            {mode === "court" && (
              <button
                onClick={() => update({ corners: cfg.corners.slice(0, -1) })}
              >
                Lùi một góc
              </button>
            )}
          </div>
          <div className="tile stack">
            <h3>Cấu hình người chơi</h3>
            {(["near", "far"] as const).map((side, i) => (
              <button
                className="spread person"
                key={side}
                aria-pressed={cfg.side === side}
                onClick={() => {
                  if (cfg.side === side) return;
                  if (
                    report &&
                    cfg.landings.length &&
                    !confirm(
                      "Đổi người sẽ xóa các điểm rơi đã gán cho bạn trong bản nháp. Tiếp tục?",
                    )
                  )
                    return;
                  update({
                    side,
                    hits: cfg.other_hits ?? [],
                    other_hits: cfg.hits,
                    responses: cfg.other_responses ?? [],
                    other_responses: cfg.responses ?? [],
                    landings: [],
                  });
                }}
              >
                <span className={"tag " + (i ? "B" : "A")}>
                  {i ? "B" : "A"}
                </span>
                <div className="flex-1 text-left">
                  <b>
                    Người {i ? "B" : "A"} {cfg.side === side && "(bạn)"}
                  </b>
                  <p>Ban đầu {i ? "xa" : "gần"} camera</p>
                </div>
                {cfg.side === side ? "◉" : "○"}
              </button>
            ))}
            <p className="hint">
              Cả hai người đều được theo dõi. Nếu đổi sân, hãy đánh dấu thời
              điểm sau khi phân tích.
            </p>
          </div>
          <div className="controls">
            <label>
              Ngày quay{" "}
              <input
                type="date"
                value={cfg.day}
                onChange={(e) => update({ day: e.target.value })}
              />
            </label>
          </div>
          <label>
            Điều kiện quay
            <input
              value={cfg.recording ?? ""}
              maxLength={120}
              placeholder="Sân, góc máy, độ cao và ánh sáng"
              onChange={(e) => update({ recording: e.target.value })}
            />
          </label>
          <button
            className="cta"
            disabled={sending || cfg.corners.length !== 4 || !cfg.day}
            onClick={() => run()}
          >
            {a?.version ? "Lưu và tính lại" : "Bắt đầu phân tích"} →
          </button>
          {report && (
            <>
              <h3>Đường cầu và điểm rơi · Người {owner}</h3>
              <p>
                Thấy cầu trong {fmt(report.summary.shuttle_ratio * 100, 1)}%
                khung hình. Vòng vàng đánh dấu cầu, dấu đỏ là đề xuất và dấu
                xanh là điểm rơi đã xác nhận. Chỉ quy đổi ra mét ở khung cầu
                chạm sàn. Một camera không đo được độ cao cầu.
              </p>
              <div className="controls">
                {report.events
                  .filter((e) => e.kind === "bounce" && e.pixel)
                  .map((e) => (
                    <button
                      key={e.frame}
                      onClick={() => setLanding(e.time, e.pixel!)}
                    >
                      Kiểm tra {fmt(e.time)} s · {e.zone}{" "}
                      {e.fallback ? "(giảm tốc)" : ""}
                    </button>
                  ))}
                <button
                  onClick={() => {
                    video.current?.pause();
                    setMode("contact");
                    edit(null);
                  }}
                >
                  + Đánh dấu điểm rơi
                </button>
              </div>
              {mode === "contact" && (
                <div className="tip">
                  Tua tới lúc chạm sàn rồi bấm đúng điểm rơi trên hình. Nếu chỉ
                  tua, hãy bấm lại để cập nhật vị trí và thời gian.
                  {mark && (
                    <>
                      <p>
                        Điểm ({mark.pixel.join(", ")}) px · {fmt(mark.time, 3)}{" "}
                        s
                      </p>
                      <div className="controls">
                        {report.gaps
                          ?.filter(
                            ([s, e]) => e < mark.time && s >= mark.time - 2,
                          )
                          .map(([s, e]) => (
                            <button key={s} onClick={() => jump(s)}>
                              Xem đoạn mất dấu {fmt(s, 3)}–{fmt(e, 3)} s
                            </button>
                          ))}
                        {report.events
                          .filter(
                            (e) =>
                              e.kind === "hit" &&
                              e.time < mark.time &&
                              e.time >= mark.time - 2,
                          )
                          .map((e) => (
                            <button key={e.frame} onClick={() => jump(e.time)}>
                              Xem cú đánh gợi ý {fmt(e.time, 3)} s
                            </button>
                          ))}
                      </div>
                      <p>
                        Kiểm tra hai giây trước điểm rơi. Dùng ±1 hình để tìm
                        lúc đối thủ chạm cầu, rồi chọn “Dùng mốc đang xem”. Mất
                        dấu không chứng minh có cú đánh.
                      </p>
                      <div className="controls">
                        <select
                          aria-label="Kết quả pha"
                          value={mark.outcome}
                          onChange={(e) =>
                            edit({ ...mark, outcome: e.target.value })
                          }
                        >
                          <option value="uncertain">Chưa rõ kết quả</option>
                          <option value="miss">Tôi không đỡ được</option>
                          <option value="other">Khác</option>
                        </select>
                        <label>
                          Đối thủ đánh (s){" "}
                          <input
                            type="number"
                            min="0"
                            step=".001"
                            value={mark.opponent_hit ?? ""}
                            onChange={(e) =>
                              edit({
                                ...mark,
                                opponent_hit:
                                  e.target.value === ""
                                    ? null
                                    : +e.target.value,
                              })
                            }
                          />
                        </label>
                        <button
                          disabled={current >= mark.time}
                          onClick={() =>
                            edit({ ...mark, opponent_hit: current })
                          }
                        >
                          Dùng mốc đang xem
                        </button>
                        <button
                          disabled={
                            mark.opponent_hit != null &&
                            mark.opponent_hit >= mark.time
                          }
                          onClick={() => {
                            update({
                              landings: [
                                ...cfg.landings.filter(
                                  (m) =>
                                    Math.abs(m.time - mark.time) >
                                    0.5 / clip.fps,
                                ),
                                mark,
                              ],
                            });
                            edit(null);
                            setMode("view");
                          }}
                        >
                          Xác nhận điểm rơi
                        </button>
                      </div>
                    </>
                  )}
                </div>
              )}
              {cfg.landings.map((m, k) => (
                <div className="controls" key={k}>
                  <button
                    onClick={() => {
                      setLanding(m.time, m.pixel);
                      edit(m);
                    }}
                  >
                    Điểm đã chọn · {fmt(m.time)} s
                  </button>
                  <button
                    onClick={() =>
                      update({
                        landings: cfg.landings.filter((_, i) => i !== k),
                      })
                    }
                  >
                    Bỏ
                  </button>
                </div>
              ))}
              {report.landings.map((m, k) => (
                <article className="evidence" key={k}>
                  <LandingMap m={m} />
                  <b>
                    {m.outcome === "miss" ? "Không đỡ được" : "Chạm sàn"} ·{" "}
                    {fmt(m.time)} s · {m.zone}
                  </b>
                  <div>
                    Điểm rơi ({m.projected_m.join(", ")}) m tính từ góc trái xa.
                  </div>
                  <div>
                    {m.zone === "sân đối thủ" || m.zone === "ngoài sân"
                      ? "Điểm rơi ngoài phần sân của bạn. Hãy kiểm tra lại góc sân và bên đang chơi."
                      : m.gap_m == null
                        ? "Thiếu dấu người tại mốc này."
                        : "Chân cách điểm rơi khoảng " +
                          fmt(m.gap_m) +
                          " m" +
                          (m.interpolated
                            ? " (có nội suy vị trí chân trong pha)"
                            : "")}
                  </div>
                  {m.available_s != null && (
                    <div>
                      Khoảng thời gian từ cú đánh của đối thủ ·{" "}
                      {fmt(m.available_s)} s
                    </div>
                  )}
                  {m.closing_m != null && (
                    <div>
                      Khoảng cách lúc đối thủ đánh · {fmt(m.start_gap_m)} m.
                      Trong khoảng này, bạn{" "}
                      {m.closing_m >= 0 ? "tiến gần" : "đi xa"} điểm rơi khoảng{" "}
                      {fmt(Math.abs(m.closing_m))} m.
                    </div>
                  )}
                  <small>
                    Khoảng cách chân đến vị trí cầu rơi không cho biết tầm với
                    của vợt hay nguyên nhân chắc chắn.
                  </small>
                </article>
              ))}
              <details>
                <summary>
                  Các mốc đánh gợi ý ·{" "}
                  {report.events.filter((e) => e.kind === "hit").length}
                </summary>
                <div className="controls">
                  {report.events
                    .filter((e) => e.kind === "hit")
                    .map((e) => (
                      <button key={e.frame} onClick={() => jump(e.time)}>
                        {fmt(e.time)} s
                      </button>
                    ))}
                </div>
              </details>
              <h3>
                {rally ? "Pha " + (index + 1) : "Toàn bộ pha"} ·{" "}
                {report.rallies.length} pha trong video
              </h3>
              <div className="controls">
                <button onClick={() => select(-1)}>Tổng hợp</button>
                {report.rallies.map((r, i) => (
                  <button
                    key={i}
                    onClick={() => {
                      setMode("view");
                      select(i);
                      jump(r.start, r.end);
                    }}
                  >
                    ▶ {i + 1} · {fmt(r.start, 1)}–{fmt(r.end, 1)} s
                  </button>
                ))}
              </div>
              <MapView
                metric={rally || detail?.summary || report.summary}
                path={rally?.path}
              />
              {report.tracking && (
                <details>
                  <summary>Chất lượng theo dõi và đoạn mất dấu</summary>
                  {(["near", "far"] as const).map((s) => {
                    const v = report.tracking![s];
                    return (
                      <div key={s}>
                        <b>
                          Sân {s === "near" ? "gần" : "xa"} ·{" "}
                          {fmt(v.observed_ratio * 100, 1)}% khung có vị trí ·{" "}
                          {v.missing_intervals.length} khoảng trống
                        </b>
                        <div className="controls">
                          {v.missing_intervals.slice(0, 40).map(([a, b]) => (
                            <button
                              key={a}
                              onClick={() =>
                                jump(
                                  Math.max(0, a - 0.3),
                                  Math.min(clip.duration_s, b + 0.3),
                                )
                              }
                            >
                              {fmt(a)}–{fmt(b)} s
                            </button>
                          ))}
                        </div>
                      </div>
                    );
                  })}
                  <p>
                    Hiển thị tối đa 40 đoạn đầu mỗi bên. Xem toàn bộ trong
                    report.json. Tỷ lệ có vị trí không đo độ chính xác.
                  </p>
                </details>
              )}
              <h3>Phản ứng và hồi vị · Người {player}</h3>
              <p>
                Chọn mốc trên video theo thứ tự. Bỏ qua bước 2 nếu đã di chuyển
                từ trước hoặc không rõ lúc bắt đầu. Bước 3 là lúc bạn đánh trả
                hoặc cầu rơi. Lưu để tính lại.
              </p>
              <div className="controls">
                <button
                  onClick={() => {
                    setContact(current);
                    setOnset(null);
                  }}
                >
                  1 · Đối thủ đánh {contact != null && fmt(contact, 3)}
                </button>
                <button
                  disabled={contact == null || current < contact}
                  onClick={() => setOnset(current)}
                >
                  2 · Bắt đầu di chuyển {onset != null && fmt(onset, 3)}
                </button>
                <button
                  disabled={
                    contact == null || current <= (onset ?? contact ?? 0)
                  }
                  onClick={() => {
                    if (contact == null) return;
                    if (
                      responses.some((r) => contact < r.end && current > r.hit)
                    ) {
                      setError("Đoạn này trùng với đoạn đã đánh dấu.");
                      return;
                    }
                    if (
                      [...hitTimes, ...cfg.switches].some(
                        (t) => contact < t && t < current,
                      )
                    ) {
                      setError(
                        "Đoạn phản ứng cần kết thúc trước khi đổi sân hoặc trước lần bạn đánh tiếp theo.",
                      );
                      return;
                    }
                    update({
                      [responseKey]: [
                        ...responses,
                        { hit: contact, onset, end: current },
                      ].sort((a, b) => a.hit - b.hit),
                    });
                    setContact(null);
                    setOnset(null);
                    setError("");
                  }}
                >
                  3 · Kết thúc đoạn
                </button>
              </div>
              {responses.map((r) => (
                <div className="controls" key={r.hit}>
                  <button onClick={() => jump(r.hit, r.end)}>
                    ▶ {fmt(r.hit)}–{fmt(r.end)} s
                  </button>
                  <button
                    onClick={() =>
                      update({
                        [responseKey]: responses.filter((x) => x.hit !== r.hit),
                      })
                    }
                  >
                    Bỏ đoạn
                  </button>
                </div>
              ))}
              {!!(detail?.summary ?? report.summary).unassigned_responses && (
                <p role="alert">
                  Có {(detail?.summary ?? report.summary).unassigned_responses}{" "}
                  đoạn vượt ranh giới pha. Hãy kiểm tra và chỉnh pha.
                </p>
              )}
              {(detail?.evidence ?? report.evidence)
                ?.filter(
                  (r) =>
                    !rally ||
                    (r.opponent_s >= rally.start && r.opponent_s < rally.end),
                )
                .map((r) => (
                  <article className="evidence" key={r.opponent_s}>
                    <b>
                      {fmt(r.opponent_s, 3)} s ·{" "}
                      {
                        {
                          already_inside:
                            "Đã ở vùng chuẩn bị khi bạn đánh trước đó",
                          returned: "Đã hồi vị trước cú đánh kế tiếp",
                          outside:
                            "Chưa về vùng chuẩn bị trước cú đánh kế tiếp",
                          unknown: "Chưa đủ mốc để kiểm tra hồi vị",
                        }[r.base]
                      }
                    </b>
                    {r.own_hit_s != null && (
                      <p>
                        Bạn đánh lúc {fmt(r.own_hit_s, 3)} s · Đối thủ đánh lúc{" "}
                        {fmt(r.opponent_s, 3)} s.
                      </p>
                    )}
                    <p>
                      {r.reaction_s == null
                        ? "Chưa xác định lúc bắt đầu di chuyển."
                        : "Độ trễ theo mốc đã chọn · " +
                          fmt(r.reaction_s, 3) +
                          " s."}{" "}
                      {r.directness_pct == null
                        ? "Chưa đủ dữ liệu tính độ trực tiếp."
                        : "Độ trực tiếp · " + fmt(r.directness_pct, 1) + "%."}
                    </p>
                    {r.base_gap_m != null && (
                      <p>
                        Khi đối thủ đánh, chân cách tâm vùng chuẩn bị{" "}
                        {fmt(r.base_gap_m)} m. Bán kính đã chọn là{" "}
                        {fmt(report.config.radius)} m.
                      </p>
                    )}
                    <button
                      onClick={() =>
                        jump(Math.max(0, r.opponent_s - 1), r.until_s)
                      }
                    >
                      Xem lại tình huống
                    </button>
                    <small>
                      Độ trực tiếp so đường thẳng giữa hai vị trí chân với quãng
                      đường đi. Chưa có đánh giá chuyên môn về kỹ năng.
                    </small>
                  </article>
                ))}
              <p>
                Để kiểm tra hồi vị, đánh dấu lần bạn đánh trước đó trong phần
                sửa pha. Vùng chuẩn bị có thể thay đổi theo tình huống.
              </p>
              <p>
                Thời gian về vùng chuẩn bị trung bình ·{" "}
                {fmt((detail?.summary ?? report.summary).return_s)} s (
                {(detail?.summary ?? report.summary).return_count} lần có dữ
                liệu). Cần đánh dấu lúc bạn đánh bên ngoài vùng và theo dõi liên
                tục đến khi quay lại.
              </p>
              <details id="edits" open={!ranges.length || undefined}>
                <summary>Sửa pha, mốc đánh, đổi sân và vùng chuẩn bị</summary>
                {ranges.map((r, i) => (
                  <div key={i} className="controls">
                    Pha {i + 1}
                    {r.map((val, j) => (
                      <label key={j}>
                        {j ? "Kết thúc" : "Bắt đầu"}{" "}
                        <input
                          type="number"
                          step=".001"
                          min="0"
                          value={val}
                          onChange={(e) => {
                            const copy = structuredClone(ranges);
                            copy[i][j] = +e.target.value;
                            update({ rallies: copy });
                          }}
                        />
                      </label>
                    ))}
                    <button
                      onClick={() =>
                        update({ rallies: ranges.filter((_, k) => k !== i) })
                      }
                    >
                      Bỏ
                    </button>
                  </div>
                ))}
                <div className="controls">
                  <button
                    onClick={() =>
                      update({
                        rallies: [
                          ...ranges,
                          [current, Math.min(clip.duration_s, current + 3)],
                        ].sort((a, b) => a[0] - b[0]) as Pair[],
                      })
                    }
                  >
                    + Pha tại mốc hiện tại
                  </button>
                  <button onClick={() => update({ rallies: null })}>
                    Tự tách lại khi lưu
                  </button>
                  {!!report.experimental_ranges?.length && (
                    <button
                      onClick={() =>
                        update({ rallies: report.experimental_ranges! })
                      }
                    >
                      Thử Random Forest · {report.experimental_ranges.length}{" "}
                      pha
                    </button>
                  )}
                </div>
                {!!report.experimental_ranges?.length && (
                  <p>
                    Random Forest đang thử nghiệm. Khi chọn, các mốc nháp sẽ
                    được thay thế. Kiểm tra khoảng nghỉ và lưu để áp dụng.
                  </p>
                )}
                {stamps(hitKey, "Người " + player + " đánh tại mốc này")}
                {stamps("switches", "Đổi sân giữa hai pha")}
                <p>
                  Vùng chuẩn bị theo hướng nhìn của bạn, từ góc trái cuối sân
                  đối thủ. Đơn vị mét.
                </p>
                <div className="controls">
                  {cfg.base.map((n, i) => (
                    <label key={i}>
                      {i ? "Y" : "X"}{" "}
                      <input
                        type="number"
                        value={n}
                        step=".05"
                        onChange={(e) => {
                          const p = structuredClone(cfg.base);
                          p[i] = +e.target.value;
                          update({ base: p });
                        }}
                      />
                    </label>
                  ))}
                  <label>
                    Bán kính{" "}
                    <input
                      type="number"
                      step=".05"
                      value={cfg.radius}
                      onChange={(e) => update({ radius: +e.target.value })}
                    />
                  </label>
                </div>
              </details>
              <p>
                Nhấn lưu để cập nhật số đo và đánh dấu điểm rơi đã xác nhận trên
                video.
              </p>
              <Button
                disabled={stage || sending || cfg.corners.length !== 4}
                onClick={() => run()}
              >
                Lưu và tính lại
              </Button>
              <div className="controls">
                <a
                  className="link"
                  href={api + url + "/sessions"}
                  target="_blank"
                  rel="noreferrer"
                >
                  Lịch sử phiên bản (JSON)
                </a>
                {[
                  "report.json",
                  "tracked.mp4",
                  "players.csv",
                  "trajectory.csv",
                  "shuttle.csv",
                ].map((name) => (
                  <a
                    className="link"
                    href={api + files + name}
                    target="_blank"
                    rel="noreferrer"
                    key={name}
                  >
                    {name}
                  </a>
                ))}
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
}
