import { useState } from "react";
import {
  Footprints,
  Gauge,
  Timer,
  ChartNoAxesCombined,
  Play,
  ChevronRight,
  ChevronLeft,
  Bot,
  Check,
} from "lucide-react";
import { Analysis, Clip, fmt, Player, phases, Pair, Summary } from "@/lib/api";
import { thumb, clock } from "./sessions";
import type { Report, Rally } from "./study";
export function Processing({
  clip,
  a,
  close,
  cancel,
}: {
  clip: Clip;
  a: Analysis;
  close: () => void;
  cancel: () => void;
}) {
  return (
    <div className="narrow stack center">
      <h1>Đang phân tích</h1>
      <p>{clip.title || clip.name}</p>
      <div
        className="ring"
        style={{
          background: "conic-gradient(#1470ff " + a.progress + "%,#dcecff 0)",
        }}
      >
        <div>
          <h2>{a.progress}%</h2>
          {phases[a.state]}
        </div>
      </div>
      <img className="still" alt="Video đang xử lý" src={thumb(clip)} />
      <div className="tile stack">
        {[
          [1, "Theo dõi cầu"],
          [42, "Nhận diện người A và B"],
          [87, "Tính chỉ số chuyển động"],
          [89, "Xuất video và báo cáo"],
        ].map(([n, s], i) => (
          <div key={n} className="row">
            {a.progress >= [42, 87, 89, 100][i] ? (
              <Check className="blue" />
            ) : (
              <span className={a.progress >= Number(n) ? "spin" : "pending"} />
            )}{" "}
            {s}
          </div>
        ))}
      </div>
      <button className="cta" onClick={close}>
        Về phiên tập
      </button>
      <button onClick={cancel}>
        {a.stale ? "Hủy tác vụ gián đoạn" : "Hủy phân tích"}
      </button>
    </div>
  );
}
function courtPath(r: Rally) {
  return r.path
    .map((p, i) =>
      p ? (i && r.path[i - 1] ? "L" : "M") + p[1] * 50 + " " + p[2] * 50 : "",
    )
    .join(" ");
}
function CourtMap({
  rallies,
  index,
  summary,
  player,
}: {
  rallies: Rally[];
  index: number;
  summary: Summary;
  player: Player;
}) {
  const [path, toggle] = useState(true);
  const heat = (rallies[index] || summary).heat,
    peak = Math.max(0.01, ...heat.flat());
  const zones = [0, 2, 4].map((i) =>
      heat
        .slice(i, i + 2)
        .flat()
        .reduce((a, b) => a + b, 0),
    ),
    total = zones.reduce((a, b) => a + b, 0);
  const color = player === "A" ? "#0765f8" : "#fa700b";
  return (
    <>
      <div className="segments">
        <button aria-pressed={path} onClick={() => toggle(true)}>
          Quỹ đạo
        </button>
        <button aria-pressed={!path} onClick={() => toggle(false)}>
          Vùng sân
        </button>
      </div>
      <div className="courtview">
        <svg viewBox="-16 -16 291 702" aria-label="Bản đồ sân đơn">
          <rect
            x="-16"
            y="-16"
            width="291"
            height="702"
            rx="10"
            fill="#409b83"
          />
          <rect width="259" height="670" fill="#bedaD5" />
          {heat.map((row, i) =>
            row.map((n, j) => (
              <rect
                key={i + "-" + j}
                x={j * 64.75}
                y={335 + (i * 335) / 6}
                width="65"
                height="56"
                opacity={n / peak}
                fill={color}
              >
                <title>{fmt(n)} s</title>
              </rect>
            )),
          )}
          <path
            d="M0 0H259V670H0Z M0 335H259 M0 236H259 M0 434H259 M129.5 0V236 M129.5 434V670"
            stroke="white"
            strokeWidth="4"
            fill="none"
          />
          {path &&
            (index >= 0 ? [rallies[index]] : rallies).map(
              (r, i) =>
                r && (
                  <path
                    key={i}
                    d={courtPath(r)}
                    stroke="white"
                    strokeWidth="4"
                    strokeDasharray="8 6"
                    fill="none"
                  />
                ),
            )}
        </svg>
        <div className="stack">
          <b>Vùng hoạt động · Người {player}</b>
          {zones.map((z, i) => (
            <div key={i} className="tile">
              {["Trước sân", "Giữa sân", "Cuối sân"][i]}
              <h3 style={{ color }}>
                {total ? fmt((z * 100) / total, 1) + "%" : "—"}
              </h3>
            </div>
          ))}
          <small>
            Tỷ lệ theo thời gian trong sân. Người đang xem luôn ở nửa dưới.
          </small>
        </div>
      </div>
    </>
  );
}
export function MatchView({
  report,
  player,
  choose,
  index,
  select,
  jump,
  edit,
  coach,
}: {
  report: Report;
  player: Player;
  choose: (p: Player) => void;
  index: number;
  select: (i: number) => void;
  jump: (start: number, end?: number) => void;
  edit: () => void;
  coach: () => void;
}) {
  const [tab, set] = useState(0);
  const players = report.players!,
    data = players[player],
    s = data.summary,
    r = data.rallies[index];
  const cards = [
    ["Quãng đường", fmt(s.distance_m, 1) + " m", Footprints],
    ["Tốc độ trung bình", fmt(s.speed_m_s, 2) + " m/s", Gauge],
    [
      "Thời gian phản ứng",
      s.reaction_s == null ? "—" : fmt(s.reaction_s, 2) + " s",
      Timer,
    ],
    [
      "Dữ liệu hợp lệ",
      s.valid_ratio == null ? "—" : fmt(s.valid_ratio * 100, 1) + "%",
      ChartNoAxesCombined,
    ],
  ] as const;
  const gaps = data.tracking.missing_intervals;
  function play(i: number) {
    const row = data.rallies[i];
    if (row) {
      select(i);
      jump(row.start, row.end);
    }
  }
  const steps: [string, keyof Summary, string][] = [
    ["Quãng đường", "distance_m", "m"],
    ["Tốc độ trung bình", "speed_m_s", "m/s"],
    ["Hồi vị trung bình", "return_s", "s"],
    ["Độ phủ sân", "coverage_pct", "%"],
    ["Dữ liệu hợp lệ", "valid_ratio", "%"],
  ];
  return (
    <div className="stack matchview">
      <div className="segments people">
        {(["A", "B"] as const).map((p) => (
          <button key={p} aria-pressed={player === p} onClick={() => choose(p)}>
            <span className={"tag " + p}>{p}</span> Người {p}
            {report.summary.player === p ? " (bạn)" : ""}
          </button>
        ))}
      </div>
      <div className="numbers">
        {cards.map(([title, value, Icon]) => (
          <div className="tile row" key={title}>
            <Icon />
            <div>
              {title}
              <h2>{value}</h2>
            </div>
          </div>
        ))}
      </div>
      <div className="segments">
        {["Pha cầu", "Bản đồ sân", "So sánh A/B"].map((t, i) => (
          <button key={t} onClick={() => set(i)} aria-pressed={tab === i}>
            {t}
          </button>
        ))}
      </div>
      {tab === 0 && (
        <>
          {data.rallies.length ? (
            <>
              <div className="spread">
                <button
                  aria-label="Pha trước"
                  disabled={index <= 0}
                  onClick={() => play(index - 1)}
                >
                  <ChevronLeft />
                </button>
                <h3>
                  {r
                    ? "Pha cầu " + (index + 1) + " / " + data.rallies.length
                    : "Toàn buổi · " + data.rallies.length + " pha"}
                </h3>
                <button
                  aria-label="Pha sau"
                  disabled={index >= data.rallies.length - 1}
                  onClick={() => play(index + 1)}
                >
                  <ChevronRight />
                </button>
              </div>
              <div className="rail">
                <button aria-pressed={index === -1} onClick={() => select(-1)}>
                  Tất cả
                </button>
                {data.rallies.map((item, i) => (
                  <button
                    key={i}
                    aria-pressed={i === index}
                    onClick={() => play(i)}
                  >
                    <Play size={16} />
                    {String(i + 1).padStart(2, "0")} · {clock(item.start)}
                  </button>
                ))}
              </div>
              {r && (
                <b>
                  {fmt(r.distance_m)} m · {fmt(r.speed_m_s)} m/s ·{" "}
                  {fmt(r.end - r.start)} s
                </b>
              )}
            </>
          ) : (
            <p>Chưa có pha hợp lệ. Chọn chỉnh mốc để thêm pha.</p>
          )}
          <div className="spread">
            <b>Mốc đánh đã xác nhận</b>
            <button onClick={edit}>Chỉnh mốc pha</button>
          </div>
          <div className="controls">
            {(["A", "B"] as const).map((p) =>
              (report.summary.player === p
                ? report.config.hits
                : (report.config.other_hits ?? [])
              )
                .filter((t) => !r || (t >= r.start && t < r.end))
                .map((t) => (
                  <button key={p + t} onClick={() => jump(t)}>
                    {p} · {fmt(t)} s
                  </button>
                )),
            )}
          </div>
          <p>
            Thấy cầu trong {fmt(report.summary.shuttle_ratio * 100, 1)}% khung
            hình. Dữ liệu hợp lệ là tỷ lệ thời gian đo được trong các pha.
          </p>
        </>
      )}
      {tab === 1 && (
        <>
          <select value={index} onChange={(e) => select(+e.target.value)}>
            <option value={-1}>Toàn buổi</option>
            {data.rallies.map((r, i) => (
              <option value={i} key={i}>
                Pha {i + 1} · {clock(r.start)}
              </option>
            ))}
          </select>
          <CourtMap
            player={player}
            summary={s}
            rallies={data.rallies}
            index={index}
          />
        </>
      )}
      {tab === 2 && (
        <>
          <div className="tile stack">
            {steps.map(([title, k, unit]) => {
              const values = [players.A.summary[k], players.B.summary[k]].map(
                (v) =>
                  typeof v === "number"
                    ? v * (k === "valid_ratio" ? 100 : 1)
                    : null,
              );
              return (
                <div key={k}>
                  <b>{title}</b>
                  <div className="pairs">
                    {values.map((v, i) => (
                      <div key={i} className={i ? "orange" : "blue"}>
                        <h3>
                          {i ? "B" : "A"} · {fmt(v, 2)} {unit}
                        </h3>
                        <div className="bar">
                          <div
                            style={{
                              width:
                                (100 * (v || 0)) /
                                  Math.max(
                                    0.001,
                                    ...values.map((n) => n || 0),
                                  ) +
                                "%",
                            }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
          <button
            onClick={() => play(Math.max(index, 0))}
            disabled={!data.rallies.length}
          >
            ▶ Xem pha minh chứng
          </button>
        </>
      )}
      <details className="tile">
        <summary>Nhận xét chuyển động · Người {player}</summary>
        <p>
          Hồi vị trung bình {fmt(s.return_s)} s · {s.return_count} lần đo. “—”
          là thiếu dữ liệu.
        </p>
        {data.rallies
          .flatMap((r) => r.returns)
          .map((m) => (
            <button key={m.hit} onClick={() => jump(m.hit, m.hit + m.return_s)}>
              ▶ {fmt(m.hit)} s · Hồi vị {fmt(m.return_s)} s
            </button>
          ))}
        {data.evidence.map((e) => (
          <button
            key={e.opponent_s}
            onClick={() => jump(Math.max(0, e.opponent_s - 1), e.until_s)}
          >
            ▶ {fmt(e.opponent_s)} s · Cách tâm {fmt(e.base_gap_m)} m · Độ trễ{" "}
            {fmt(e.reaction_s)} s
          </button>
        ))}
      </details>
      <div className="hint">
        {gaps.length} đoạn thiếu vị trí người {player} ·{" "}
        {fmt(gaps.reduce((n, [a, b]) => n + b - a, 0))} s trong video. A bắt đầu
        gần, B bắt đầu xa. Cần đánh dấu khi đổi sân.
      </div>
      <button className="cta" onClick={coach}>
        <Bot /> Hỏi AI Coach
      </button>
    </div>
  );
}
