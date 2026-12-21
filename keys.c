#include <errno.h>
#include <fcntl.h>
#include <linux/input.h>
#include <linux/uinput.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

// Single owner: the evdev loop. Each press goes idle -> pending -> fired ->
// idle, or pending -> idle on an early release. Kernel repeats never create a
// new press.
#define HOLD 600
struct press {
  int state;
  unsigned at;
};
static struct press buttons[2];
static void sendkey(int code, int value);
static void click(int code) {
  sendkey(code, 1);
  sendkey(code, 0);
}
static int tick(unsigned now) {
  int timeout = -1;
  for (int i = 0; i < 2; i++)
    if (buttons[i].state == 1) {
      unsigned age = now - buttons[i].at;
      if (age >= HOLD) {
        buttons[i].state = 2;
        click(i ? KEY_NEXTSONG : KEY_PREVIOUSSONG);
      } else if (timeout < 0 || timeout > HOLD - (int)age)
        timeout = HOLD - age;
    }
  return timeout;
}
static void key(int code, int val, unsigned now) {
  tick(now);
  if (code != KEY_VOLUMEUP && code != KEY_VOLUMEDOWN) {
    sendkey(code, val);
    return;
  }
  struct press *p = &buttons[code == KEY_VOLUMEUP];
  if (val == 1 && !p->state) {
    p->state = 1;
    p->at = now;
  }
  if (val == 0) {
    if (p->state == 1)
      click(code);
    p->state = 0;
  }
}
static int bit(unsigned char *buf, int k) {
  return buf[k / 8] & (1 << (k % 8));
}
static int is_adc(unsigned char *bits) {
  return bit(bits, 114) && bit(bits, 115) && bit(bits, 164) &&
         bit(bits, KEY_NEXTSONG) && !bit(bits, 116);
}
// PC28 shares a keyboard with power. Observe it without grabbing PC31.
static int is_gpio(unsigned char *bits) {
  return bit(bits, KEY_F13) && bit(bits, KEY_POWER);
}
static void gpio_event(int code, int value) {
  if (code == KEY_F13 && (value == 1 || value == 0))
    sendkey(KEY_PREVIOUSSONG, value);
}
#ifdef TEST
#include <assert.h>
static int events[32], count;
static void sendkey(int code, int value) {
  events[count++] = value ? code : -code;
}
int main(void) {
  unsigned char adc[KEY_CNT / 8] = {0};
  int keys[] = {KEY_VOLUMEUP, KEY_VOLUMEDOWN, KEY_PLAYPAUSE, KEY_NEXTSONG};
  for (int i = 0; i < 4; i++)
    adc[keys[i] / 8] |= 1 << (keys[i] % 8);
  assert(is_adc(adc));
  adc[KEY_POWER / 8] |= 1 << (KEY_POWER % 8);
  assert(!is_adc(adc));
  assert(!is_gpio(adc));
  unsigned char gpio[KEY_CNT / 8] = {0};
  gpio[KEY_POWER / 8] |= 1 << (KEY_POWER % 8);
  assert(!is_gpio(gpio));
  gpio[KEY_F13 / 8] |= 1 << (KEY_F13 % 8);
  assert(is_gpio(gpio) && !is_adc(gpio));
  key(163, 1, 0);
  key(163, 0, 10);
  gpio_event(KEY_POWER, 1);
  gpio_event(183, 1);
  gpio_event(183, 2);
  gpio_event(183, 0);
  gpio_event(KEY_POWER, 0);
  assert(count == 4 && events[0] == 163 && events[1] == -163 &&
         events[2] == 165 && events[3] == -165);
  puts("Top Next, bottom Previous, no duplicate power or repeat OK");
  for (int c = 114; c <= 115; c++)
    for (unsigned ms = 1; ms < 3000; ms++) {
      count = 0;
      key(c, 1, 0);
      key(c, 2, ms / 2);
      tick(ms);
      tick(ms + 0);
      key(c, 0, ms);
      key(c, 0, ms);
      int want = ms < 600 ? c : (c == 115 ? 163 : 165);
      assert(count == 2 && events[0] == want && events[1] == -want);
    }
  count = 0;
  key(115, 1, 0);
  key(114, 1, 100);
  tick(600);
  key(114, 0, 601);
  key(115, 0, 602);
  assert(count == 4 && events[0] == 163 && events[2] == 114);
  count = 0;
  key(164, 1, 0);
  key(164, 0, 10);
  key(163, 1, 15);
  key(163, 0, 20);
  assert(count == 4 && events[0] == 164 && events[2] == 163 &&
         events[3] == -163);
  puts("5998 duration cases, overlap and passthrough OK");
}
#else
static int out;
static void fail(const char *msg) {
  perror(msg);
  exit(1);
}
static void sendkey(int code, int value) {
  struct input_event pair[2] = {0};
  pair[0].type = EV_KEY;
  pair[0].code = code;
  pair[0].value = value;
  for (int i = 0; i < 2; i++)
    if (write(out, pair + i, sizeof pair[i]) != sizeof pair[i])
      fail("uinput write");
}
static unsigned now(void) {
  struct timespec t;
  if (clock_gettime(CLOCK_MONOTONIC, &t))
    fail("clock");
  return (unsigned)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}
static int find_input(int (*matches)(unsigned char *)) {
  for (int i = 0; i < 32; i++) {
    char path[64];
    snprintf(path, sizeof path, "/dev/input/event%d", i);
    int fd = open(path, O_RDONLY | O_NONBLOCK);
    if (fd < 0)
      continue;
    unsigned char bits[KEY_CNT / 8] = {0};
    if (ioctl(fd, EVIOCGBIT(EV_KEY, sizeof bits), bits) > 0 && matches(bits))
      return fd;
    close(fd);
  }
  return -1;
}
int main(void) {
  int gpio = find_input(is_gpio);
  int fd = find_input(is_adc), clockid = CLOCK_MONOTONIC;
  if (fd < 0 || ioctl(fd, EVIOCSCLOCKID, &clockid) < 0)
    fail("V1 ADC");
  out = open("/dev/uinput", O_WRONLY);
  if (out < 0)
    out = open("/dev/input/uinput", O_WRONLY);
  if (out < 0 || ioctl(out, UI_SET_EVBIT, EV_KEY) < 0)
    fail("uinput");
  int codes[] = {114, 115, 163, 164, 165};
  for (int i = 0; i < 5; i++)
    if (ioctl(out, UI_SET_KEYBIT, codes[i]) < 0)
      fail("keybit");
  struct uinput_user_dev dev = {0};
  dev.id.bustype = BUS_VIRTUAL;
  strcpy(dev.name, "V1 media controls");
  if (write(out, &dev, sizeof dev) != sizeof dev ||
      ioctl(out, UI_DEV_CREATE) < 0)
    fail("create");
  if (ioctl(fd, EVIOCGRAB, 1) < 0)
    fail("grab");
  pid_t child = fork();
  if (child < 0)
    fail("fork");
  if (child > 0)
    return 0;
  struct pollfd p[] = {{fd, POLLIN, 0}, {gpio, POLLIN, 0}};
  for (int wait = -1;;) {
    if (poll(p, 2, wait) < 0) {
      if (errno == EINTR)
        continue;
      fail("poll");
    }
    if (p[0].revents & ~POLLIN)
      fail("ADC disconnected");
    struct input_event e;
    if (p[1].revents & ~POLLIN) {
      close(p[1].fd);
      p[1].fd = -1;
    } else if (p[1].revents & POLLIN) {
      while (read(gpio, &e, sizeof e) == sizeof e) {
        if (e.type == EV_KEY)
          gpio_event(e.code, e.value);
      }
    }
    while (read(fd, &e, sizeof e) == sizeof e) {
      if (e.type == EV_SYN && e.code == SYN_DROPPED)
        return 1;
      if (e.type == EV_KEY)
        key(e.code, e.value,
            (unsigned)e.time.tv_sec * 1000 + e.time.tv_usec / 1000);
    }
    if (errno != EAGAIN)
      fail("read");
    wait = tick(now());
  }
}
#endif
