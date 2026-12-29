import { useEffect, useState } from "react";
import { Bot, Send, Play, Info } from "lucide-react";
import { api, Clip, Player, Summary, request, fmt } from "@/lib/api";
import { clock } from "./sessions";
type Session = {
  summary: Summary;
  rallies: {
    start: number;
    end: number;
    distance_m: number | null;
    returns: { hit: number; return_s: number }[];
  }[];
  evidence: {
    opponent_s: number;
    reaction_s: number | null;
    base_gap_m?: number;
  }[];
  tracking: { missing_intervals: number[][] };
};
type Answer = { text: string; t?: number };
function answer(message: string, data: Session): Answer {
  const q = message
    .toLocaleLowerCase("vi")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replaceAll("đ", "d");
  const s = data.summary,
    first = data.rallies[0]?.start;
  if (/hoi vi|tro ve/.test(q)) {
    const back = data.rallies
      .flatMap((r) => r.returns)
      .sort((a, b) => b.return_s - a.return_s)[0];
    return back
      ? {
          text:
            "Hồi vị trung bình " +
            fmt(s.return_s) +
            " s trên " +
            s.return_count +
            " lần. Lần lâu nhất mất " +
            fmt(back.return_s) +
            " s. Xem lại từ lúc chạm cầu và kiểm tra đường trở về vùng đã chọn.",
          t: back.hit,
        }
      : {
          text: "Chưa đo được hồi vị. Trong báo cáo, đánh dấu lúc người này đánh ngoài vùng chuẩn bị rồi lưu lại.",
          t: first,
        };
  }
  if (/phan ung|chuan bi/.test(q)) {
    const e =
      data.evidence.find((e) => e.reaction_s != null) ?? data.evidence[0];
    return {
      text:
        (s.reaction_s == null
          ? "Chưa có đủ mốc phản ứng. Hãy đánh dấu lúc đối thủ đánh và lúc bắt đầu di chuyển."
          : "Độ trễ trung bình theo mốc đã chọn là " +
            fmt(s.reaction_s, 3) +
            " s.") +
        (e?.base_gap_m != null
          ? " Ở mốc đối thủ đánh, chân cách tâm vùng chuẩn bị " +
            fmt(e.base_gap_m) +
            " m."
          : ""),
      t: e?.opponent_s,
    };
  }
  if (/quang duong|toc do|di chuyen|pha/.test(q)) {
    const i = q.match(/pha\s*(\d+)/)?.[1],
      r = i ? data.rallies[Number(i) - 1] : undefined;
    if (i)
      return r
        ? {
            text:
              "Pha " +
              i +
              " · " +
              fmt(r.distance_m) +
              " m từ giây " +
              fmt(r.start) +
              " đến " +
              fmt(r.end) +
              ".",
            t: r.start,
          }
        : { text: "Không có pha này trong báo cáo." };
    return {
      text:
        "Trong " +
        s.rally_count +
        " pha, đo được " +
        fmt(s.distance_m) +
        " m với tốc độ trung bình " +
        fmt(s.speed_m_s) +
        " m/s. Hãy mở bản đồ để kiểm tra theo từng pha.",
      t: first,
    };
  }
  if (/mat dau|thieu|tin cay/.test(q))
    return {
      text:
        "Có " +
        data.tracking.missing_intervals.length +
        " đoạn mất dấu. Tỷ lệ thời gian đo được trong các pha là " +
        fmt(s.valid_ratio == null ? null : s.valid_ratio * 100, 1) +
        "%.",
      t: data.tracking.missing_intervals[0]?.[0],
    };
  if (/san|vi tri/.test(q))
    return {
      text:
        "Độ phủ " +
        fmt(s.coverage_pct, 1) +
        "% trên lưới 24 ô. Tỷ lệ thời gian ở nửa trước là " +
        fmt(s.front_pct, 1) +
        "%.",
      t: first,
    };
  return {
    text: "Mình có thể tra cứu quãng đường, tốc độ, từng pha, hồi vị, phản ứng, mất dấu và độ phủ sân. Chưa có nguồn huấn luyện đã kiểm chứng để đề xuất bài tập.",
  };
}
export function Coach({
  clips,
  focus,
}: {
  clips: Clip[];
  focus?: { id: string; player: Player };
}) {
  const done = clips.filter((c) => c.analysis?.version);
  const [id, choose] = useState(focus?.id ?? ""),
    [player, side] = useState<Player>(focus?.player ?? "A"),
    [data, set] = useState<Record<Player, Session>>(),
    [error, msg] = useState(""),
    [query, edit] = useState(""),
    [history, add] = useState<{ q: string; a: Answer }[]>([]),
    [stamp, seek] = useState<number>();
  const clip = done.find((c) => c.id === id) ?? done[0];
  const url = clip ? "/videos/" + clip.id + "/analysis/" : "";
  useEffect(() => {
    let ok = true;
    set(undefined);
    msg("");
    if (url)
      request(url + "report.json")
        .then((r) => {
          if (ok) {
            set(r.players);
            if (!r.players) msg("Mở báo cáo và lưu lại để cập nhật nhãn A/B.");
          }
        })
        .catch(() => msg("Không tải được báo cáo."));
    return () => {
      ok = false;
    };
  }, [url, clip?.analysis?.version]);
  useEffect(() => {
    add([]);
    seek(undefined);
    edit("");
  }, [url, player]);
  if (!clip)
    return (
      <div className="tile stack">
        <p>Cần một video đã phân tích để xem số liệu của từng người.</p>
        <a className="cta" href="#upload">
          Video mới
        </a>
      </div>
    );
  const current = data?.[player];
  function ask(q: string) {
    if (current && q.trim()) {
      add((old) => [...old, { q, a: answer(q, current) }]);
      edit("");
      seek(undefined);
    }
  }
  return (
    <div className="stack narrow">
      <p className="hint">
        Tra cứu báo cáo theo từ khóa, có video minh chứng. Chưa bật RAG hoặc tư
        vấn bài tập.
      </p>
      <select
        aria-label="Phiên tập"
        value={clip.id}
        onChange={(e) => choose(e.target.value)}
      >
        {done.map((c) => (
          <option value={c.id} key={c.id}>
            {c.title || c.name}
          </option>
        ))}
      </select>
      <div className="segments">
        {(["A", "B"] as const).map((p) => (
          <button key={p} aria-pressed={player === p} onClick={() => side(p)}>
            Người {p}
          </button>
        ))}
      </div>
      {error && <p>{error}</p>}
      {current && (
        <>
          <div className="controls">
            {["Hồi vị thế nào?", "Phản ứng", "Quãng đường", "Độ phủ sân"].map(
              (q) => (
                <button key={q} onClick={() => ask(q)}>
                  {q}
                </button>
              ),
            )}
          </div>
          {history.map(({ q, a }, i) => (
            <div className="stack" key={i}>
              <div className="bubble">{q}</div>
              <div className="row">
                <Bot />
                <div className="tile">
                  {a.text}
                  {a.t != null && (
                    <button className="mini" onClick={() => seek(a.t)}>
                      <Play /> Video · {clock(a.t)}
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))}
          {stamp != null && (
            <video
              key={stamp}
              src={api + url + "tracked.mp4#t=" + Math.max(0, stamp - 0.5)}
              controls
              autoPlay
              muted
              playsInline
            />
          )}
          {!!current.tracking.missing_intervals.length && (
            <div className="warn row">
              <Info />
              Mất dấu ở {current.tracking.missing_intervals.length} đoạn trong
              video.
            </div>
          )}
          <form
            className="row"
            onSubmit={(e) => {
              e.preventDefault();
              ask(query);
            }}
          >
            <input
              placeholder="Hỏi về buổi tập…"
              value={query}
              onChange={(e) => edit(e.target.value)}
            />
            <button aria-label="Gửi" className="mini">
              <Send />
            </button>
          </form>
        </>
      )}
    </div>
  );
}
