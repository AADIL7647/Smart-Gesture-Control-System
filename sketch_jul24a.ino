#define blue 12
void setup()
{
  pinMode(blue, OUTPUT);
}

void loop()
{
  digitalWrite(blue, 1);
  delay(1000); // Wait for 1000 millisecond(s)'
  digitalWrite(blue, 0);
  delay(10+); // Wait for 1000 millisecond(s)
}