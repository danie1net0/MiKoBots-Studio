// A board made of nothing but Motor_move.h, for test_motor_move.py: it runs the moves it
// is given and counts the steps the drivers would see.
//
// Usage: motor_move_board <steps per degree> <loops before stop, or -1> <target>...
// Prints, for each target, where the board says the joint is and the steps it took.

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>

using std::abs;
using std::max;

#define HIGH 1
#define LOW 0

const int STEP_PIN = 0;
const int DIR_PIN = 1;

struct Servo {
  void writeMicroseconds(float) {}
};

// the fields and types of ESP32_robot_controller.ino
struct {
  float StepPerDeg;
  int DirJoint;
  int MaxSpeed;
  int MaxAccel;
} JointsInfo[1];

struct {
  float PosJStart;
  double PosJEnd;
  float PosJCur;
  long PosJDelta;
} robot[1];

struct {
  int step_pin;
  int dir_pin;
  bool motor_type;
  bool servo_dir;
  Servo* servo;
} motors[1];

int NUMBER_OF_JOINTS = 1;
int stop = false;
int pauze = false;
bool deviceDisconnected = false;

int direction = 1;
long steps = 0;
long loopsBeforeStop = -1;

void digitalWrite(int pin, int level) {
  if (pin == DIR_PIN) {
    direction = level == HIGH ? 1 : -1;
    return;
  }

  if (level == LOW) {
    steps += direction;
    return;
  }

  if (loopsBeforeStop == 0) {
    stop = true;
  }

  loopsBeforeStop--;
}

void delay(int) {}
void delayMicroseconds(float) {}
void ForwardKinematic_6_PosEnd() {}
void ForwardKinematic_3_PosEnd() {}

#include "Motor_move.h"

int main(int count, char** arguments) {
  JointsInfo[0].StepPerDeg = atof(arguments[1]);
  JointsInfo[0].DirJoint = 1;
  JointsInfo[0].MaxSpeed = 100;
  JointsInfo[0].MaxAccel = 1000;
  loopsBeforeStop = atol(arguments[2]);
  motors[0].step_pin = STEP_PIN;
  motors[0].dir_pin = DIR_PIN;

  for (int i = 3; i < count; i++) {
    robot[0].PosJEnd = atof(arguments[i]);
    MotorMoveJ(50, 50, 0, 0);
    printf("%.6f %.6f %ld\n", robot[0].PosJEnd, robot[0].PosJStart, steps);
  }
}
