/**
 * Google Apps Script: приём email'ов от Telegram-бота и запись в таблицу.
 *
 * Установка:
 * 1. Откройте Google Таблицу → Расширения → Apps Script.
 * 2. Вставьте этот код, сохраните.
 * 3. Развернуть → Новое развёртывание → тип «Веб-приложение»,
 *    «Запуск от имени: Я», «Доступ: Все» → Развернуть.
 * 4. Скопируйте URL /exec и задайте его боту как SHEET_WEBHOOK_URL.
 */
function doPost(e) {
  var lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    var body = JSON.parse(e.postData.contents);
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sh = ss.getSheetByName('Задача 2');
    if (!sh) {
      sh = ss.insertSheet('Задача 2');
      sh.appendRow(['Дата', 'Email', 'Кто прислал', 'Chat ID']);
    }
    if (!body.email) {
      return ContentService.createTextOutput('no email');
    }
    sh.appendRow([new Date(), body.email, body.user || '', body.chat_id || '']);
    return ContentService.createTextOutput('ok');
  } finally {
    lock.releaseLock();
  }
}
