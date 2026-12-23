const byte PINS[] = {2, 3, 4};
const byte N = sizeof(PINS);
bool pressed[N];

void setup() {
  Serial.begin(9600);
  pinMode(LED_BUILTIN, OUTPUT);
  for (byte i = 0; i < N; i++) pinMode(PINS[i], INPUT_PULLUP);
  Serial.println("ready");
}

void loop() {
  bool any = false;
  for (byte i = 0; i < N; i++) {
    bool now = digitalRead(PINS[i]) == LOW;
    if (now != pressed[i]) {
      pressed[i] = now;
      Serial.print(i + 1);
      Serial.println(now ? " down" : " up");
    }
    any |= now;
  }
  digitalWrite(LED_BUILTIN, any);
  delay(20);
}