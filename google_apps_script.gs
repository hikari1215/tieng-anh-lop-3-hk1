/**
 * Google Apps Script — Backend lưu bài nộp & ghi âm Speaking cho
 * Web luyện thi Tiếng Anh lớp 3 (Cuối học kì 1, Global Success Tập 1)
 *
 * Cách cài đặt nhanh (3 phút):
 * 1. Tạo 1 Google Sheet mới.
 * 2. Vào Tiện ích mở rộng -> Apps Script, xóa code cũ và dán toàn bộ file này.
 * 3. Đổi giá trị TEACHER_PIN bên dưới thành mã PIN riêng của bạn, rồi bấm Lưu (Ctrl+S).
 * 4. Bấm Triển khai (Deploy) -> Tùy chọn triển khai mới -> Ứng dụng web (Web app):
 *    - Thực thi dưới dạng (Execute as): Tôi (Me)
 *    - Người có quyền truy cập (Who has access): Bất kỳ ai (Anyone)
 * 5. Cấp quyền Google Sheets & Google Drive, copy URL đuôi /exec dán vào web.
 */

const TEACHER_PIN = "123456"; // <-- Đổi mã PIN riêng của bạn trước khi Deploy!
const SHEET_NAME = "BaiNop";
const AUDIO_FOLDER_NAME = "TiengAnh3_HK1_Speaking_Audio";

const HEADERS = [
  "submissionId",
  "timestamp",
  "studentName",
  "studentClass",
  "examId",
  "examTitle",
  "mode",
  "autoScore",
  "manualScore",
  "totalScore",
  "status",
  "answersJson",
  "speakingAudioLinksJson",
  "writingOverridesJson",
  "speakingGradesJson",
  "teacherNote"
];

function jsonOut_(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

function getOrCreateSheet_() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = ss.getSheetByName(SHEET_NAME);
  if (!sheet) {
    sheet = ss.insertSheet(SHEET_NAME);
    sheet.appendRow(HEADERS);
    sheet.setFrozenRows(1);
    sheet.getRange(1, 1, 1, HEADERS.length).setFontWeight("bold");
  }
  return sheet;
}

function getOrCreateAudioFolder_() {
  const folders = DriveApp.getFoldersByName(AUDIO_FOLDER_NAME);
  if (folders.hasNext()) {
    return folders.next();
  }
  return DriveApp.createFolder(AUDIO_FOLDER_NAME);
}

function safeName_(str) {
  return String(str || "hoc_sinh")
    .trim()
    .replace(/[^\p{L}\p{N}_-]+/gu, "_")
    .replace(/^_+|_+$/g, "")
    .slice(0, 40) || "hoc_sinh";
}

function extFromMime_(mimeType) {
  const m = String(mimeType || "").toLowerCase();
  if (m.indexOf("mp4") !== -1 || m.indexOf("m4a") !== -1) return "m4a";
  if (m.indexOf("ogg") !== -1) return "ogg";
  if (m.indexOf("wav") !== -1) return "wav";
  if (m.indexOf("mpeg") !== -1 || m.indexOf("mp3") !== -1) return "mp3";
  return "webm";
}

function doGet(e) {
  try {
    const params = (e && e.parameter) || {};
    const action = String(params.action || "ping");

    if (action === "ping") {
      return jsonOut_({ ok: true, service: "tieng-anh-3-hk1" });
    }

    if (String(params.pin || "") !== TEACHER_PIN) {
      return jsonOut_({ ok: false, error: "Sai mã PIN giáo viên." });
    }

    if (action === "list") {
      const sheet = getOrCreateSheet_();
      const rows = sheet.getDataRange().getValues();
      const submissions = [];
      for (let i = 1; i < rows.length; i++) {
        const r = rows[i];
        if (!r[0]) continue;
        submissions.push({
          submissionId: String(r[0]),
          timestamp: String(r[1]),
          studentName: String(r[2]),
          studentClass: String(r[3]),
          examId: String(r[4]),
          examTitle: String(r[5]),
          mode: String(r[6]),
          autoScore: Number(r[7] || 0),
          manualScore: Number(r[8] || 0),
          totalScore: Number(r[9] || 0),
          status: String(r[10] || "Chờ chấm"),
          answers: safeJsonParse_(r[11], {}),
          speakingAudioLinks: safeJsonParse_(r[12], {}),
          writingOverrides: safeJsonParse_(r[13], {}),
          speakingGrades: safeJsonParse_(r[14], {}),
          teacherNote: String(r[15] || "")
        });
      }
      submissions.reverse();
      return jsonOut_({ ok: true, submissions: submissions });
    }

    if (action === "audio") {
      const fileId = String(params.fileId || "").trim();
      if (!fileId) return jsonOut_({ ok: false, error: "Thiếu fileId." });
      const file = DriveApp.getFileById(fileId);
      const blob = file.getBlob();
      return jsonOut_({
        ok: true,
        mimeType: blob.getContentType() || "audio/webm",
        base64: Utilities.base64Encode(blob.getBytes())
      });
    }

    return jsonOut_({ ok: false, error: "Hành động không hợp lệ: " + action });
  } catch (err) {
    return jsonOut_({ ok: false, error: String(err && err.message ? err.message : err) });
  }
}

function doPost(e) {
  try {
    const raw = (e && e.postData && e.postData.contents) || "{}";
    const payload = JSON.parse(raw);
    const action = String(payload.action || "submit");

    if (action === "submit") {
      const sheet = getOrCreateSheet_();
      const rand = Math.random().toString(36).slice(2, 6).toUpperCase();
      const submissionId = "SUB-" + Date.now() + "-" + rand;
      const nowIso = new Date().toISOString();

      const speakingAudioLinks = {};
      const speakingAudios = payload.speakingAudios || {};
      const audioKeys = Object.keys(speakingAudios);
      let savedAudioCount = 0;

      if (audioKeys.length > 0) {
        const folder = getOrCreateAudioFolder_();
        const studentSlug = safeName_(payload.studentName);
        for (let i = 0; i < audioKeys.length; i++) {
          const qId = audioKeys[i];
          const item = speakingAudios[qId];
          if (!item || !item.base64) continue;
          const mimeType = String(item.mimeType || "audio/webm");
          const ext = extFromMime_(mimeType);
          const bytes = Utilities.base64Decode(item.base64);
          const fileName = submissionId + "_" + studentSlug + "_" + qId + "." + ext;
          const blob = Utilities.newBlob(bytes, mimeType, fileName);
          const file = folder.createFile(blob);
          file.setSharing(DriveApp.Access.ANYONE_WITH_LINK, DriveApp.Permission.VIEW);
          speakingAudioLinks[qId] = {
            fileId: file.getId(),
            url: file.getUrl(),
            mimeType: mimeType
          };
          savedAudioCount++;
        }
      }

      const pendingCount = Number(payload.pendingCount || 0);
      const status = pendingCount > 0 ? "Chờ chấm" : "Đã chấm";

      sheet.appendRow([
        submissionId,
        nowIso,
        String(payload.studentName || "Không tên"),
        String(payload.studentClass || ""),
        String(payload.examId || ""),
        String(payload.examTitle || ""),
        String(payload.mode || "exam"),
        Number(payload.autoScore || 0),
        Number(payload.manualScore || 0),
        Number(payload.totalScore || 0),
        status,
        JSON.stringify(payload.answers || {}),
        JSON.stringify(speakingAudioLinks),
        JSON.stringify(payload.writingOverrides || {}),
        JSON.stringify(payload.speakingGrades || {}),
        String(payload.teacherNote || "")
      ]);

      return jsonOut_({
        ok: true,
        submissionId: submissionId,
        savedAudioCount: savedAudioCount
      });
    }

    if (action === "save_grade") {
      if (String(payload.pin || "") !== TEACHER_PIN) {
        return jsonOut_({ ok: false, error: "Sai mã PIN giáo viên." });
      }
      const targetId = String(payload.submissionId || "");
      const sheet = getOrCreateSheet_();
      const rows = sheet.getDataRange().getValues();
      for (let i = 1; i < rows.length; i++) {
        if (String(rows[i][0]) === targetId) {
          const rowNum = i + 1;
          const pendingCount = Number(payload.pendingCount || 0);
          const status = pendingCount > 0 ? "Chờ chấm" : "Đã chấm";
          sheet.getRange(rowNum, 9).setValue(Number(payload.manualScore || 0));
          sheet.getRange(rowNum, 10).setValue(Number(payload.totalScore || 0));
          sheet.getRange(rowNum, 11).setValue(status);
          sheet.getRange(rowNum, 14).setValue(JSON.stringify(payload.writingOverrides || {}));
          sheet.getRange(rowNum, 15).setValue(JSON.stringify(payload.speakingGrades || {}));
          sheet.getRange(rowNum, 16).setValue(String(payload.teacherNote || ""));
          return jsonOut_({ ok: true, status: status });
        }
      }
      return jsonOut_({ ok: false, error: "Không tìm thấy bài nộp: " + targetId });
    }

    return jsonOut_({ ok: false, error: "Hành động không hợp lệ: " + action });
  } catch (err) {
    return jsonOut_({ ok: false, error: String(err && err.message ? err.message : err) });
  }
}

function safeJsonParse_(val, fallback) {
  try {
    return val ? JSON.parse(String(val)) : fallback;
  } catch (e) {
    return fallback;
  }
}
