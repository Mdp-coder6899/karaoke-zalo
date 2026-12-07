import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import dotenv from "dotenv";
import { Zalo, ThreadType } from "zca-js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT_DIR = path.resolve(__dirname, "..");

dotenv.config({ path: path.join(ROOT_DIR, ".env") });

const BACKEND_URL = (process.env.BACKEND_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
const FAMILY_PIN = (process.env.FAMILY_PIN || "").trim();
const AUTO_DETECT_YOUTUBE = (process.env.AUTO_DETECT_YOUTUBE || "true").toLowerCase() !== "false";
const ALLOWED_THREAD_IDS = new Set(
  (process.env.ALLOWED_THREAD_IDS || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean)
);

const YOUTUBE_REGEX =
  /https?:\/\/(?:www\.|m\.|music\.)?(?:youtube\.com|youtu\.be)\/[^\s"'<>]+/i;

const processingMsgIds = new Set();

function extractTextFromMessage(data) {
  const content = data?.content;
  if (typeof content === "string") {
    return content.trim();
  }
  if (content && typeof content === "object") {
    // Zalo thuong boc link YouTube trong object link preview (href / title / description)
    return [content.href, content.title, content.description]
      .filter((v) => typeof v === "string" && v.trim())
      .join(" ");
  }
  return "";
}

function extractYoutubeUrl(text) {
  const match = text.match(YOUTUBE_REGEX);
  return match ? match[0].replace(/[.,);!?]+$/, "") : null;
}

function apiHeaders() {
  const headers = { "Content-Type": "application/json" };
  if (FAMILY_PIN) headers["X-Family-Pin"] = FAMILY_PIN;
  return headers;
}

async function convertViaBackend(youtubeUrl) {
  const startRes = await fetch(`${BACKEND_URL}/api/convert`, {
    method: "POST",
    headers: apiHeaders(),
    body: JSON.stringify({ url: youtubeUrl }),
  });

  const startData = await startRes.json().catch(() => ({}));
  if (!startRes.ok) {
    throw new Error(startData.detail || `Backend trả về lỗi HTTP ${startRes.status}`);
  }

  if (startData.status === "done" && startData.file_path) {
    return startData;
  }

  const jobId = startData.job_id;
  for (let i = 0; i < 180; i++) {
    await new Promise((r) => setTimeout(r, 1500));
    const pollRes = await fetch(`${BACKEND_URL}/api/jobs/${jobId}`, {
      headers: apiHeaders(),
    });
    const job = await pollRes.json().catch(() => ({}));
    if (!pollRes.ok) {
      throw new Error(job.detail || "Mất kết nối với Backend.");
    }
    if (job.status === "done") {
      return job;
    }
    if (job.status === "error") {
      throw new Error(job.error || job.message || "Chuyển đổi thất bại.");
    }
  }

  throw new Error("Quá thời gian chờ chuyển đổi MP3.");
}

async function main() {
  console.log("==================================================");
  console.log("  KARAOKE ZALO BOT (Dung tai khoan Zalo phu!)");
  console.log("==================================================");
  console.log(`Backend API: ${BACKEND_URL}`);
  console.log(
    ALLOWED_THREAD_IDS.size > 0
      ? `Nhom/Nguoi duoc phep: ${Array.from(ALLOWED_THREAD_IDS).join(", ")}`
      : "Chua gioi han ALLOWED_THREAD_IDS -> Hay nhan '!id' trong nhom gia dinh de lay ID!"
  );
  console.log("");

  const zalo = new Zalo({
    selfListen: true,
    logging: false,
  });

  const qrPath = path.join(__dirname, "qr.png");
  console.log("Dang tao ma QR dang nhap Zalo...");
  console.log(`(Ban co the mo anh ${qrPath} de quet bang app Zalo neu QR tren man hinh kho nhin)`);

  const api = await zalo.loginQR({ qrPath });
  const ownId = api.getOwnId();
  console.log(`\n[OK] Dang nhap Zalo thanh cong! Account ID: ${ownId}`);
  console.log("Dang lang nghe tin nhan YouTube trong nhom gia dinh...\n");

  api.listener.on("message", async (message) => {
    try {
      const msgId = message?.data?.msgId;
      if (msgId && processingMsgIds.has(msgId)) return;

      const text = extractTextFromMessage(message?.data);
      if (!text) return;

      // Tranh lap vo han voi tin nhan do chinh bot gui ra
      if (/^(🎵|✅|⚠️|🆔)/.test(text)) return;

      const threadId = String(message.threadId || "");
      const threadType = message.type ?? ThreadType.User;

      // Lenh tien ich lay ID nhom gia dinh
      if (text.toLowerCase() === "!id") {
        await api.sendMessage(
          {
            msg: `🆔 Thread ID của cuộc trò chuyện này là:\n${threadId}\n\nHãy dán ID này vào mục ALLOWED_THREAD_IDS trong file .env rồi khởi động lại bot.`,
            quote: message.data,
          },
          threadId,
          threadType
        );
        return;
      }

      // Chi xu ly trong cac nhom/nguoi dung duoc cho phep (neu da cau hinh)
      if (ALLOWED_THREAD_IDS.size > 0 && !ALLOWED_THREAD_IDS.has(threadId)) {
        return;
      }

      // Neu tat che do tu dong bat link thi yeu cau cu phap "!mp3 <link>"
      if (!AUTO_DETECT_YOUTUBE && !text.toLowerCase().startsWith("!mp3")) {
        return;
      }

      const ytUrl = extractYoutubeUrl(text);
      if (!ytUrl) return;

      if (msgId) {
        processingMsgIds.add(msgId);
        setTimeout(() => processingMsgIds.delete(msgId), 60_000);
      }

      console.log(`[Nhan link] Thread=${threadId} | URL=${ytUrl}`);

      await api.sendMessage(
        {
          msg: "🎵 Đang tải và chuyển sang MP3 Karaoke, đợi vài giây nhé...",
          quote: message.data,
        },
        threadId,
        threadType
      );

      const result = await convertViaBackend(ytUrl);
      const mp3Path = result.file_path;

      if (!mp3Path || !fs.existsSync(mp3Path)) {
        throw new Error("Không tìm thấy file MP3 sau khi chuyển đổi.");
      }

      const songTitle = result.song?.title || path.basename(mp3Path);
      const sizeMb = ((result.song?.file_size || fs.statSync(mp3Path).size) / (1024 * 1024)).toFixed(1);

      await api.sendMessage(
        {
          msg: `✅ Xong rồi đây!\n🎤 ${songTitle} (${sizeMb} MB)`,
          attachments: [mp3Path],
          quote: message.data,
        },
        threadId,
        threadType
      );

      console.log(`[Da gui MP3] ${songTitle} -> Thread=${threadId}`);
    } catch (err) {
      console.error("[Loi xu ly tin nhan]:", err?.message || err);
      try {
        await api.sendMessage(
          {
            msg: `⚠️ Không chuyển đổi được bài này: ${err?.message || "Lỗi không xác định"}`,
            quote: message?.data,
          },
          String(message.threadId),
          message.type ?? ThreadType.User
        );
      } catch (_) {}
    }
  });

  api.listener.start();
}

main().catch((err) => {
  console.error("Loi khoi dong Zalo Bot:", err);
  process.exit(1);
});
