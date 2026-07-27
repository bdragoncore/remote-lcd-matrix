/*
  firebeetle_lcd.ino  –  FireBeetle ESP32-E  →  HD44780 20x2 LCD

  Tested module: Kyocera DMC20261NY-LY-CME-CPN-1593E20-B0
  (standard HD44780-compatible, 5 V logic, 20×2 character)

  Architecture:
    Browser / curl / Python service  ──HTTP──►  ESP32 REST endpoint  ──GPIO──►  HD44780 LCD

  LCD wiring (HD44780 16-pin, 4-bit mode, read disabled):

    Pin  Label  →  Connection
    ────────────────────────────────────────────────────────
     1   VSS    →  FireBeetle GND
     2   VDD    →  FireBeetle VCC (5 V from USB-C when
                   connected; do NOT rely on 3.3 V)
     3   VEE    →  GND (tie direct — full contrast, no pot)
     4   RS     →  GPIO 16
     5   R/W    →  GND       (read disabled — tie direct)
     6   E      →  GPIO 17
     7–10 D0–D3 →  not connected in 4-bit mode
    11   D4     →  GPIO 21
    12   D5     →  GPIO 22
    13   D6     →  GPIO 25
    14   D7     →  GPIO 26
    15   A      →  220 Ω resistor → 5 V  (backlight anode)
    16   K      →  GND               (backlight cathode)

  GPIO mapping — ADJUST THESE TO MATCH YOUR ACTUAL WIRING
  ═══════════════════════════════════════════════════════
*/

#include <WiFi.h>
#include <WebServer.h>
#include <ESPmDNS.h>
#include <LiquidCrystal.h>
#include "secrets.h"

// ── GPIO assignments (placeholder — verify before connecting) ──────
const int LCD_RS = 16;
const int LCD_E  = 17;
const int LCD_D4 = 21;
const int LCD_D5 = 22;
const int LCD_D6 = 25;
const int LCD_D7 = 26;

const int LCD_COLS = 20;
const int LCD_ROWS = 2;

// ── Globals ────────────────────────────────────────────────────────
LiquidCrystal lcd(LCD_RS, LCD_E, LCD_D4, LCD_D5, LCD_D6, LCD_D7);
WebServer server(80);

// ── Scroll state ───────────────────────────────────────────────────
struct ScrollState {
  bool active;
  String text;
  unsigned int pos;
  unsigned long speed;
  unsigned long lastMove;
};

ScrollState scroll[LCD_ROWS] = {{false, "", 0, 300, 0}, {false, "", 0, 300, 0}};

// ── Typewriter / print-stream state ──────────────────────────────
int curRow = 0;
int curCol = 0;
String typeBuf = "";
bool typingActive = false;
unsigned long typeSpeed = 0;
unsigned long typeLast = 0;

// ── Helpers ────────────────────────────────────────────────────────

String pad20(const String &s) {
  String out = s.substring(0, LCD_COLS);
  while (out.length() < LCD_COLS) out += ' ';
  return out;
}

String jsonExtractString(const String &json, const String &key) {
  String search = "\"" + key + "\"";
  int idx = json.indexOf(search);
  if (idx < 0) return "";
  int start = json.indexOf('"', idx + search.length());
  if (start < 0) return "";
  int end = json.indexOf('"', start + 1);
  if (end <= start) return "";
  return json.substring(start + 1, end);
}

int jsonExtractInt(const String &json, const String &key, int defaultVal) {
  String search = "\"" + key + "\"";
  int idx = json.indexOf(search);
  if (idx < 0) return defaultVal;
  int colon = json.indexOf(':', idx + search.length());
  if (colon < 0) return defaultVal;
  int end = json.indexOf(',', colon + 1);
  if (end < 0) end = json.indexOf('}', colon + 1);
  if (end <= colon) return defaultVal;
  return json.substring(colon + 1, end).toInt();
}

void renderStatic(int line, const String &text) {
  scroll[line].active = false;
  String padded = pad20(text);
  lcd.setCursor(0, line);
  lcd.print(padded);
}

void writeLcd(const String &line1, const String &line2) {
  lcd.clear();
  renderStatic(0, line1);
  renderStatic(1, line2);
}

void stopScroll(int line) {
  if (line < 0 || line >= LCD_ROWS) return;
  scroll[line].active = false;
}

void startScroll(int line, const String &text, unsigned long speed) {
  if (line < 0 || line >= LCD_ROWS) return;
  scroll[line].active = true;
  scroll[line].text = text;
  scroll[line].pos = 0;
  scroll[line].speed = speed;
  scroll[line].lastMove = millis();
  lcd.setCursor(0, line);
  lcd.print(text.substring(0, LCD_COLS));
  for (int i = text.length(); i < LCD_COLS; i++) lcd.print(' ');
}

void renderScroll() {
  unsigned long now = millis();
  for (int i = 0; i < LCD_ROWS; i++) {
    if (!scroll[i].active) continue;
    if (now - scroll[i].lastMove < scroll[i].speed) continue;
    scroll[i].lastMove = now;
    int len = scroll[i].text.length();
    if (len <= LCD_COLS) continue;
    scroll[i].pos++;
    if (scroll[i].pos >= len) scroll[i].pos = 0;
    lcd.setCursor(0, i);
    int remaining = len - scroll[i].pos;
    if (remaining >= LCD_COLS) {
      lcd.print(scroll[i].text.substring(scroll[i].pos, scroll[i].pos + LCD_COLS));
    } else {
      lcd.print(scroll[i].text.substring(scroll[i].pos));
      lcd.print(scroll[i].text.substring(0, LCD_COLS - remaining));
    }
  }
}

// ── Typewriter / print-stream ──────────────────────────────────
// Characters append at a cursor. At the end of a row we wrap to the
// next row; after the last row we clear the display and restart at
// (row 0, col 0). Control chars: '\r' home column, '\n' next row,
// '\f' clear + home.

void writeChar(char c) {
  if (c == '\n') {
    curRow++;
    curCol = 0;
    if (curRow >= LCD_ROWS) {
      lcd.clear();
      curRow = 0;
    }
    return;
  }
  if (c == '\r') {
    curCol = 0;
    return;
  }
  if (c == '\f') {
    lcd.clear();
    curRow = 0;
    curCol = 0;
    return;
  }
  if (curCol >= LCD_COLS) {
    curCol = 0;
    curRow++;
    if (curRow >= LCD_ROWS) {
      lcd.clear();
      curRow = 0;
    }
  }
  lcd.setCursor(curCol, curRow);
  lcd.write(c);
  curCol++;
}

void printText(const String &s) {
  for (int i = 0; i < s.length(); i++) writeChar(s[i]);
}

void renderTypewriter() {
  if (!typingActive) return;
  unsigned long now = millis();
  if (now - typeLast < typeSpeed) return;
  typeLast = now;
  if (typeBuf.length() == 0) {
    typingActive = false;
    return;
  }
  char c = typeBuf[0];
  typeBuf.remove(0, 1);
  writeChar(c);
  if (typeBuf.length() == 0) typingActive = false;
}

// ── JSON response helper ───────────────────────────────────────────

void sendJson(int code, const String &body) {
  server.send(code, "application/json", body);
}

void sendError(int code, const String &msg) {
  String json = "{\"error\":\"";
  json += msg;
  json += "\"}";
  sendJson(code, json);
}

// ── REST handlers ──────────────────────────────────────────────────

void handleHealth() {
  sendJson(200, R"({"status":"ok"})");
}

void handleStatus() {
  String json = "{";
  json += "\"status\":\"ok\",";
  json += "\"uptime\":" + String(millis() / 1000);
  json += "}";
  sendJson(200, json);
}

void handleLcdPut() {
  if (!server.hasArg("plain")) {
    sendError(400, "missing body");
    return;
  }
  String body = server.arg("plain");
  String line1 = jsonExtractString(body, "line1");
  String line2 = jsonExtractString(body, "line2");
  writeLcd(line1, line2);
  String json = "{";
  json += "\"status\":\"ok\",";
  json += "\"line1\":\"" + pad20(line1) + "\",";
  json += "\"line2\":\"" + pad20(line2) + "\"";
  json += "}";
  sendJson(200, json);
}

void handleLcdLine() {
  if (!server.hasArg("plain")) {
    sendError(400, "missing body");
    return;
  }
  String body = server.arg("plain");
  int line = jsonExtractInt(body, "line", 0);
  if (line < 0 || line >= LCD_ROWS) {
    sendError(400, "invalid line");
    return;
  }
  String text = jsonExtractString(body, "text");
  renderStatic(line, text);
  String json = "{";
  json += "\"status\":\"ok\",";
  json += "\"line\":" + String(line) + ",";
  json += "\"text\":\"" + pad20(text) + "\"";
  json += "}";
  sendJson(200, json);
}

void handleLcdClear() {
  lcd.clear();
  stopScroll(0);
  stopScroll(1);
  sendJson(200, R"({"status":"ok"})");
}

void handleLcdScrollStart() {
  if (!server.hasArg("plain")) {
    sendError(400, "missing body");
    return;
  }
  String body = server.arg("plain");
  int line = jsonExtractInt(body, "line", 0);
  if (line < 0 || line >= LCD_ROWS) {
    sendError(400, "invalid line");
    return;
  }
  String text = jsonExtractString(body, "text");
  if (text.length() == 0) {
    sendError(400, "missing text");
    return;
  }
  unsigned long speed = jsonExtractInt(body, "speed", 300);
  if (speed < 50) speed = 50;
  startScroll(line, text, speed);
  String json = "{";
  json += "\"status\":\"ok\",";
  json += "\"line\":" + String(line) + ",";
  json += "\"speed\":" + String(speed);
  json += "}";
  sendJson(200, json);
}

void handleLcdScrollStop() {
  if (!server.hasArg("plain")) {
    sendError(400, "missing body");
    return;
  }
  String body = server.arg("plain");
  int line = jsonExtractInt(body, "line", 0);
  if (line < 0 || line >= LCD_ROWS) {
    sendError(400, "invalid line");
    return;
  }
  stopScroll(line);
  String json = "{";
  json += "\"status\":\"ok\",";
  json += "\"line\":" + String(line);
  json += "}";
  sendJson(200, json);
}

void handleLcdPrint() {
  if (!server.hasArg("plain")) {
    sendError(400, "missing body");
    return;
  }
  String body = server.arg("plain");
  String text = jsonExtractString(body, "text");
  if (text.length() == 0) {
    sendError(400, "missing text");
    return;
  }
  bool clearFirst = jsonExtractInt(body, "clear", 0) == 1;
  int speed = jsonExtractInt(body, "speed", 0);
  if (speed < 0) speed = 0;
  if (speed > 2000) speed = 2000;

  stopScroll(0);
  stopScroll(1);

  if (clearFirst) {
    lcd.clear();
    curRow = 0;
    curCol = 0;
  }

  if (speed == 0) {
    printText(text);
    sendJson(200, R"({"status":"ok"})");
  } else {
    typeBuf += text;
    typingActive = true;
    typeSpeed = speed;
    typeLast = millis();
    String json = "{\"status\":\"ok\",\"queued\":";
    json += String(text.length());
    json += "}";
    sendJson(200, json);
  }
}

void handleNotFound() {
  sendJson(404, R"({"error":"not found"})");
}

// ── Setup & Loop ───────────────────────────────────────────────────

void forceLcdPinsLow() {
  // Force all LCD control/data pins LOW before library init to discharge
  // any floating/glitched state from a dirty power-down.
  pinMode(LCD_RS, OUTPUT);
  pinMode(LCD_E, OUTPUT);
  pinMode(LCD_D4, OUTPUT);
  pinMode(LCD_D5, OUTPUT);
  pinMode(LCD_D6, OUTPUT);
  pinMode(LCD_D7, OUTPUT);
  digitalWrite(LCD_RS, LOW);
  digitalWrite(LCD_E, LOW);
  digitalWrite(LCD_D4, LOW);
  digitalWrite(LCD_D5, LOW);
  digitalWrite(LCD_D6, LOW);
  digitalWrite(LCD_D7, LOW);
  delay(100);  // let the LCD settle
}

void setup() {
  Serial.begin(115200);
  delay(2000);
  Serial.println();
  Serial.println("FireBeetle LCD starting...");

  // Long power-on delay to let the LCD module stabilize after a glitchy
  // power cycle — the HD44780 needs its VCC rail clean before init.
  forceLcdPinsLow();

  lcd.begin(LCD_COLS, LCD_ROWS);
  delay(50);
  lcd.clear();        // extra-clear after init to flush DDRAM
  delay(5);

  lcd.setCursor(6, 0);
  lcd.print("Dragon!");
  lcd.setCursor(7, 1);
  lcd.print("Here!");

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print("Connecting...");
  lcd.setCursor(0, 1);
  lcd.print(String(WIFI_SSID).substring(0, LCD_COLS));

  Serial.print("Connecting to Wi-Fi");
  int dotCount = 0;
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
    dotCount = (dotCount + 1) % 4;
    lcd.setCursor(13, 0);
    if (dotCount == 0) lcd.print("   ");
    else if (dotCount == 1) lcd.print(".  ");
    else if (dotCount == 2) lcd.print(".. ");
    else lcd.print("...");
  }
  Serial.println();
  Serial.print("Connected. IP address: ");
  Serial.println(WiFi.localIP());

  bool mdnsOk = MDNS.begin("matrix-lcd");
  if (!mdnsOk) {
    Serial.println("mDNS failed");
  } else {
    MDNS.addService("http", "tcp", 80);
    Serial.println("http://matrix-lcd.local");
  }

  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print(mdnsOk ? "matrix-lcd.local" : "mDNS failed");
  lcd.setCursor(0, 1);
  lcd.print(WiFi.localIP());

  server.on("/health", HTTP_GET, handleHealth);
  server.on("/api/v1/status", HTTP_GET, handleStatus);
  server.on("/api/v1/lcd", HTTP_PUT, handleLcdPut);
  server.on("/api/v1/lcd/line", HTTP_POST, handleLcdLine);
  server.on("/api/v1/lcd/clear", HTTP_POST, handleLcdClear);
  server.on("/api/v1/lcd/scroll", HTTP_POST, handleLcdScrollStart);
  server.on("/api/v1/lcd/scroll/stop", HTTP_POST, handleLcdScrollStop);
  server.on("/api/v1/lcd/print", HTTP_POST, handleLcdPrint);
  server.onNotFound(handleNotFound);
  server.begin();
  Serial.println("HTTP server started on port 80");
}

void loop() {
  server.handleClient();
  renderScroll();
  renderTypewriter();
}
