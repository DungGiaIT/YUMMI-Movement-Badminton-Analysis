"use client";
import { useEffect, useState } from "react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, Clip, request, fmt, Summary } from "@/lib/api";
type Period = {
  period: string;
  m_per_min: number;
  sessions: number;
  valid_s: number;
};
export function Progress({
  clips,
  chosen,
}: {
  clips: Clip[];
  chosen: string[];
}) {
  const done = clips.filter(
    (c) => c.analysis?.state === "done" && c.analysis.summary,
  );
  const [period, setPeriod] = useState("week"),
    [rows, setRows] = useState<Period[]>([]),
    [a, setA] = useState(chosen[0] ?? done[1]?.id),
    [b, setB] = useState(chosen[1] ?? done[0]?.id);
  const [from, start] = useState(""),
    [to, end] = useState(""),
    [metric, select] = useState("return_s"),
    [show, video] = useState(false);
  const sessions = done
    .filter(
      (c) =>
        (!from || c.analysis!.settings.day >= from) &&
        (!to || c.analysis!.settings.day <= to),
    )
    .sort((x, y) =>
      x.analysis!.settings.day.localeCompare(y.analysis!.settings.day),
    );
  const series = sessions.map((c) => ({
    day: c.analysis!.settings.day.slice(5).split("-").reverse().join("/"),
    value: c.analysis!.summary![metric as keyof Summary] as number | null,
    title: c.title || c.name,
  }));
  const [error, setError] = useState("");
  useEffect(() => {
    let ignore = false;
    request("/progress?period=" + period)
      .then((x) => {
        if (!ignore) {
          setRows(x);
          setError("");
        }
      })
      .catch(() => setError("Không tải được tiến độ."));
    return () => {
      ignore = true;
    };
  }, [period, clips]);
  const first = done.find((c) => c.id === a)?.analysis?.summary,
    second = done.find((c) => c.id === b)?.analysis?.summary;
  const settingsA = done.find((c) => c.id === a)?.analysis?.settings;
  const settingsB = done.find((c) => c.id === b)?.analysis?.settings;
  const issues = [
    (!first?.models?.pose ||
      !second?.models?.pose ||
      first.measurement_version !== second.measurement_version ||
      Object.keys(first.models).length !== Object.keys(second.models).length ||
      Object.keys(first.models).some(
        (k) => !first.models?.[k] || first.models[k] !== second.models?.[k],
      )) &&
      "khác hoặc thiếu phiên bản mô hình",
    (!settingsA?.recording?.trim() ||
      settingsA.recording.trim() !== settingsB?.recording?.trim()) &&
      "khác hoặc thiếu điều kiện quay",
    (JSON.stringify(settingsA?.base) !== JSON.stringify(settingsB?.base) ||
      settingsA?.radius !== settingsB?.radius) &&
      "vùng chuẩn bị khác nhau",
    [first, second].some(
      (s) =>
        !s?.tracking ||
        Math.min(s.tracking.near, s.tracking.far) < 0.8 ||
        (s.valid_ratio ?? 0) < 0.8,
    ) && "thiếu dữ liệu theo dõi hoặc tỷ lệ dưới 80%",
  ].filter(Boolean);
  const metrics: [string, keyof Summary][] = [
    ["Quãng đường (m)", "distance_m"],
    ["Thời gian pha (s)", "active_s"],
    ["Thời gian đo được (s)", "valid_s"],
    ["Thời lượng trung bình / pha (s)", "avg_rally_s"],
    ["Mét / phút có dữ liệu", "m_per_min"],
    ["Tốc độ (m/s)", "speed_m_s"],
    ["Độ phủ (%)", "coverage_pct"],
    ["Bên trái (%)", "left_pct"],
    ["Phía trước (%)", "front_pct"],
    ["Về vùng chuẩn bị (s)", "return_s"],
  ];
  return (
    <section className="panel study">
      <p>Theo dõi thay đổi chỉ số qua các buổi tập.</p>
      <div className="pairs">
        <label>
          Từ ngày
          <input
            type="date"
            value={from}
            onChange={(e) => start(e.target.value)}
          />
        </label>
        <label>
          Đến ngày
          <input type="date" value={to} onChange={(e) => end(e.target.value)} />
        </label>
      </div>
      <select
        aria-label="Chỉ số tiến bộ"
        value={metric}
        onChange={(e) => select(e.target.value)}
      >
        <option value="return_s">Hồi vị (s)</option>
        <option value="distance_m">Quãng đường (m)</option>
        <option value="speed_m_s">Tốc độ (m/s)</option>
        <option value="reaction_s">Phản ứng (s)</option>
        <option value="coverage_pct">Độ phủ (%)</option>
      </select>
      {series.some((r) => r.value != null) ? (
        <ResponsiveContainer width="100%" height={216}>
          <AreaChart data={series}>
            <XAxis dataKey="day" />
            <YAxis width={44} />
            <Tooltip
              labelFormatter={(_, payload) => payload?.[0]?.payload?.title}
            />
            <Area
              dataKey="value"
              name="Chỉ số"
              strokeWidth={3}
              stroke="#1468ff"
              dot={{ r: 5 }}
              fill="#aad2ff"
            />
          </AreaChart>
        </ResponsiveContainer>
      ) : (
        <p className="hint">Không có số đo này trong khoảng đã chọn.</p>
      )}
      <h3>Mét di chuyển / phút · Toàn bộ lịch sử</h3>
      <select
        aria-label="Chu kỳ"
        value={period}
        onChange={(e) => setPeriod(e.target.value)}
      >
        <option value="week">Theo tuần</option>
        <option value="month">Theo tháng</option>
      </select>
      {error && <p>{error}</p>}
      {rows.length ? (
        <>
          <ResponsiveContainer width="100%" height={230}>
            <BarChart data={rows}>
              <XAxis dataKey="period" />
              <YAxis />
              <Tooltip />
              <Bar fill="#236bdb" dataKey="m_per_min" name="Mét/phút" />
            </BarChart>
          </ResponsiveContainer>
          <p>
            {rows
              .map(
                (r) =>
                  r.period +
                  " · " +
                  r.sessions +
                  " video · " +
                  fmt(r.valid_s, 1) +
                  " s",
              )
              .join(" / ")}
          </p>
        </>
      ) : (
        <p>Chưa có số đo hợp lệ. Hãy phân tích một video đánh đơn.</p>
      )}
      <h3>So sánh hai buổi</h3>
      {done.length < 2 ? (
        <p>Cần hai video đã có báo cáo.</p>
      ) : (
        <>
          <div className="pairs">
            {[a, b].map((id, k) => (
              <label key={k}>
                {k ? "Buổi B" : "Buổi A"}
                <select
                  value={id || ""}
                  onChange={(e) => (k ? setB : setA)(e.target.value)}
                >
                  <option value="">Chọn video</option>
                  {done.map((c) => (
                    <option value={c.id} key={c.id}>
                      {c.analysis!.settings.day} · {c.title || c.name}
                    </option>
                  ))}
                </select>
              </label>
            ))}
          </div>
          {first && second && a !== b ? (
            <>
              {issues.length > 0 && (
                <p className="tip">
                  Chỉ nên xem số liệu riêng từng buổi vì {issues.join(", ")}.
                  Chưa thể kết luận tiến bộ.
                </p>
              )}
              <table>
                <thead>
                  <tr>
                    <th>Chỉ số</th>
                    <th>A</th>
                    <th>B</th>
                    <th>B − A</th>
                  </tr>
                </thead>
                <tbody>
                  {metrics.map(([label, key]) => {
                    const x = first[key] as number | null,
                      y = second[key] as number | null;
                    return (
                      <tr key={key}>
                        <td>{label}</td>
                        <td>{fmt(x)}</td>
                        <td>{fmt(y)}</td>
                        <td>{fmt(x != null && y != null ? y - x : null)}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
              <button className="cta" onClick={() => video(!show)}>
                {show ? "Ẩn video" : "Xem video đối chiếu"}
              </button>
              {show && (
                <div className="pairs">
                  {[a, b].map((id) => (
                    <video
                      key={id}
                      playsInline
                      controls
                      src={api + "/videos/" + id + "/analysis/tracked.mp4"}
                    />
                  ))}
                </div>
              )}
              <h3>So theo thời lượng pha</h3>
              {Object.entries(first.buckets).map(([label, x]) => {
                const y = second.buckets[label];
                return (
                  <div key={label}>
                    {label} · A {fmt(x.m_per_min, 1)} ({x.n} pha) · B{" "}
                    {fmt(y.m_per_min, 1)} ({y.n} pha) m/phút
                  </div>
                );
              })}
              <p>
                Chỉ đối chiếu khi cách quay, vùng chuẩn bị, thời lượng pha và tỷ
                lệ theo dõi tương đương. Đi nhiều hơn có thể do đối thủ hoặc thế
                trận thay đổi.
              </p>
            </>
          ) : (
            <p>Hãy chọn hai video khác nhau.</p>
          )}
        </>
      )}
    </section>
  );
}
