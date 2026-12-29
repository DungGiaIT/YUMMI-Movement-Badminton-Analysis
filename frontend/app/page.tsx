"use client";
import { useState, useEffect, useRef, useCallback } from "react";
import {
  House,
  UserRound,
  SquarePlay,
  Bot,
  Bell,
  ArrowLeft,
} from "lucide-react";
import { Upload, Welcome, Sessions } from "@/components/sessions";
import { Coach } from "@/components/coach";
import { Brand } from "@/components/account";
import { api, request, User, Clip, active, phases } from "@/lib/api";
import { Account } from "@/components/account";
import { Study } from "@/components/study";
import { Progress } from "@/components/progress";
const tabs = [
  ["overview", "Tổng quan", House],
  ["history", "Phiên tập", SquarePlay],
  ["coach", "AI Coach", Bot],
  ["profile", "Hồ sơ", UserRound],
] as const;
const names: Record<string, string> = {
  upload: "Video mới",
  progress: "Tiến bộ",
  history: "Phiên tập",
  overview: "Tổng quan",
  coach: "AI Coach",
  profile: "Hồ sơ",
};
export default function Dashboard() {
  const [tab, setTab] = useState("overview"),
    [clips, setClips] = useState<Clip[]>([]),
    [online, setOnline] = useState<boolean>(),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const [focus, focusOn] = useState<{ id: string; player: "A" | "B" }>();
  const [me, setMe] = useState<User | null | undefined>(),
    [opened, open] = useState(""),
    [chosen, choose] = useState<string[]>([]),
    [alerts, show] = useState(false);

  const xhr = useRef<XMLHttpRequest | null>(null);
  const [percent, progress] = useState<number | null>(null);
  const load = useCallback(async () => {
    try {
      setClips(await request("/videos"));
      setOnline(true);
    } catch {
      setOnline(false);
    }
  }, []);
  useEffect(() => {
    function navigate() {
      setTab(
        Object.hasOwn(names, location.hash.slice(1))
          ? location.hash.slice(1)
          : "overview",
      );
      open("");
      show(false);
      window.scrollTo(0, 0);
      setError("");
    }
    navigate();
    window.addEventListener("hashchange", navigate);
    const signedOut = () => {
      setMe(null);
      setClips([]);
      choose([]);
      show(false);
      open("");
    };
    window.addEventListener("signedout", signedOut);
    request("/auth/me")
      .then(setMe)
      .catch(() => setMe(null));
    return () => {
      window.removeEventListener("signedout", signedOut);
      window.removeEventListener("hashchange", navigate);
    };
  }, [load]);
  useEffect(() => {
    if (!me) return;
    if (
      online &&
      !clips.some(
        (c) => active(c.analysis) || ["queued", "running"].includes(c.status),
      )
    )
      return;
    const timer = setInterval(load, 3000);
    return () => clearInterval(timer);
  }, [clips, online, load, me]);
  useEffect(() => {
    if (me) load();
  }, [me, load]);
  function change(user: User | null) {
    if (!user || !me) {
      location.hash = "overview";
      open("");
      setClips([]);
      choose([]);
      show(false);
    }
    setMe(user);
  }
  const current = clips.find((c) => c.id === opened);
  async function submit(file?: File, id?: string, title = "") {
    if (busy || (!file && !id)) return;
    setError("");
    setBusy(true);
    try {
      if (file) {
        progress(0);
        let uploaded = "";
        await new Promise<void>((resolve, reject) => {
          const req = new XMLHttpRequest();
          xhr.current = req;
          req.open(
            "POST",
            api +
              "/videos?name=" +
              encodeURIComponent(file.name) +
              "&title=" +
              encodeURIComponent(title),
          );
          req.withCredentials = true;
          req.upload.onprogress = (e) => {
            if (e.lengthComputable)
              progress(Math.round((e.loaded * 100) / e.total));
          };
          req.onabort = () => reject(Error("Đã dừng tải video."));
          req.onerror = () => reject(Error("Mất kết nối khi tải video."));
          req.onload = () => {
            if (req.status === 201) {
              uploaded = JSON.parse(req.responseText).id;
              return resolve();
            }
            if (req.status === 401)
              window.dispatchEvent(new Event("signedout"));
            reject(
              Error(
                req.status === 413
                  ? "Tệp vượt hạn mức dung lượng."
                  : "Không tải được. Kiểm tra video, định dạng, chiều xoay và thời lượng.",
              ),
            );
          };
          req.send(file);
        });
        open(uploaded);
        window.scrollTo(0, 0);
      } else await request("/videos/" + id + "/pose", { method: "POST" });
      await load();
      if (file) {
        show(false);
        window.scrollTo(0, 0);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Không thể kết nối");
    } finally {
      xhr.current = null;
      progress(null);
      setBusy(false);
    }
  }
  if (me === undefined) return <main>Đang kết nối…</main>;
  if (!me) return <Account me={null} change={change} />;
  const overview = tab === "overview";
  function view(id: string) {
    open(id);
    show(false);
    window.scrollTo(0, 0);
  }
  const list = (
    <Sessions
      clips={clips}
      recent={overview}
      chosen={chosen}
      choose={choose}
      open={view}
      pose={(id) => submit(undefined, id)}
      busy={busy}
      remove={async (c) => {
        if (
          !confirm(
            "Xóa video và toàn bộ kết quả của " + (c.title || c.name) + "?",
          )
        )
          return;
        try {
          await request("/videos/" + c.id, { method: "DELETE" });
          choose(chosen.filter((x) => x !== c.id));
          await load();
        } catch (e) {
          setError((e as Error).message);
        }
      }}
    />
  );
  return (
    <div className="shell">
      <aside>
        <div className="topbar">
          <div onClick={() => view("")}>
            <Brand />
          </div>
          <nav>
            {tabs.map(([key, label, Icon]) => (
              <a
                href={"#" + key}
                key={key}
                onClick={() => view("")}
                aria-current={
                  key ===
                  (current || ["upload", "progress"].includes(tab)
                    ? "history"
                    : tab)
                    ? "page"
                    : undefined
                }
              >
                <Icon />
                {label}
              </a>
            ))}
          </nav>
          <button
            className="bell"
            aria-label="Thông báo"
            aria-expanded={alerts}
            onClick={() => show(!alerts)}
          >
            <Bell />
            {clips.some((c) => active(c.analysis)) && <i />}
          </button>
          {alerts && (
            <div className="notices tile stack">
              <b>Thông báo phiên tập</b>
              {clips
                .filter((c) => c.analysis)
                .slice(0, 5)
                .map((c) => (
                  <button key={c.id} onClick={() => view(c.id)}>
                    {c.title || c.name} · {phases[c.analysis!.state]}{" "}
                    {c.analysis!.progress}%
                  </button>
                ))}
              {!clips.some((c) => c.analysis) && "Chưa có phân tích."}
            </div>
          )}
        </div>
      </aside>
      <main>
        {online === false && (
          <p className="warn">Mất kết nối máy chủ. Đang thử lại…</p>
        )}
        {error && <p role="alert">{error}</p>}
        {current ? (
          <Study
            key={current.id}
            clip={current}
            coach={(p) => {
              focusOn({ id: current.id, player: p });
              location.hash = "coach";
            }}
            load={load}
            close={() => {
              view("");
              if (tab === "upload") location.hash = "history";
            }}
          />
        ) : (
          <>
            <div className="row titlebar">
              {!overview && (
                <button
                  aria-label="Quay lại"
                  onClick={() =>
                    (location.hash =
                      tab === "progress" ? "history" : "overview")
                  }
                >
                  <ArrowLeft />
                </button>
              )}
              <h1>{names[tab]}</h1>
            </div>
            {overview ? (
              <div className="overview">
                <Welcome />
                {list}
              </div>
            ) : tab === "history" ? (
              <div className="narrow">{list}</div>
            ) : tab === "upload" ? (
              <Upload
                busy={busy}
                percent={percent}
                cancel={() => xhr.current?.abort()}
                send={(f, t) => submit(f, undefined, t)}
              />
            ) : tab === "profile" ? (
              <Account me={me} change={change} />
            ) : tab === "progress" ? (
              <Progress clips={clips} chosen={chosen} />
            ) : (
              <Coach clips={clips} focus={focus} />
            )}
          </>
        )}
      </main>
    </div>
  );
}
