#include <sys/wait.h>
// Run against simulated framebuffer pages and Linux input records.
#include <assert.h>
#include <linux/fb.h>
#include <sys/ioctl.h>
static int offset, broken, reject_pan;
static int fb_ioctl(int fd, unsigned long op, void *arg) {
  if (broken || (reject_pan && op == FBIOPAN_DISPLAY))
    return -1;
  struct fb_var_screeninfo *v = arg;
  if (op == FBIOGET_VSCREENINFO)
    v->yoffset = offset;
  else if (op == FBIOPAN_DISPLAY)
    offset = v->yoffset;
  else
    return -1;
  return 0;
}
#define ioctl(fd, op, arg) fb_ioctl(fd, op, (void *)(arg))
#include "panel.c"
static unsigned char rgb[3 * PIXELS] = {255, 0, 0, 0, 255, 0, 0, 0, 255};
static void emit(int fd, int type, int code, int val, int want) {
  struct input_event e = {.type = type, .code = code, .value = val};
  assert(write(fd, &e, sizeof e) == sizeof e);
  int x, y;
  assert(panel_event(&x, &y) == want);
  if (want == 6)
    assert(x == 239 && y == 319);
}
int main(void) {
  int touch[2], keys[2];
  assert(!pipe(touch) && !pipe(keys));
  inputs[0].fd = touch[0];
  inputs[1].fd = keys[0];
  pages = mmap(NULL, 4 * PIXELS, PROT_READ | PROT_WRITE,
               MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
  assert(pages != MAP_FAILED);
  broken = 1;
  assert(panel_draw(rgb) < 0);
  broken = 0;
  assert(!panel_draw(rgb) && offset == 320);
  assert(back()[0] == 0xf800 && back()[1] == 0x7e0 && back()[2] == 31);
  emit(keys[1], EV_KEY, KEY_NEXTSONG, 1, 1);
  emit(keys[1], EV_KEY, KEY_PREVIOUSSONG, 1, 2);
  emit(keys[1], EV_KEY, KEY_PLAYPAUSE, 1, 3);
  emit(keys[1], EV_KEY, KEY_VOLUMEUP, 1, 4);
  emit(keys[1], EV_KEY, KEY_VOLUMEDOWN, 1, 5);
  emit(touch[1], EV_KEY, BTN_TOUCH, 1, 0);
  emit(touch[1], EV_ABS, ABS_MT_POSITION_X, 239, 0);
  emit(touch[1], EV_ABS, ABS_MT_POSITION_Y, 319, 0);
  emit(touch[1], EV_SYN, SYN_REPORT, 0, 6);
  emit(touch[1], EV_KEY, BTN_TOUCH, 0, 0);
  emit(touch[1], EV_SYN, SYN_REPORT, 0, 7);
  back()[0] = 123;
  assert(panel_draw(rgb) < 0 && back()[0] == 123);
  assert(!panel_close() && offset == 0);
  inputs[0].fd = inputs[1].fd = -1;
  for (int changed = 0; changed <= 1; changed++) {
    showing = 0;
    offset = mode.yoffset = 320;
    pages = mmap(NULL, 4 * PIXELS, PROT_READ | PROT_WRITE,
                 MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    assert(pages != MAP_FAILED);
    pages[PIXELS] = 456;
    reject_pan = 0;
    assert(!panel_draw(rgb));
    if (changed)
      back()[0] = 123;
    reject_pan = 1;
    // Inspect shared pixels after the child closes its mapping.
    pid_t pid = fork();
    assert(pid >= 0);
    if (!pid)
      _exit(panel_close() == 0 ? 1 : 0);
    int status;
    assert(waitpid(pid, &status, 0) == pid && status == 0);
    assert(back()[0] == (changed ? 123 : 456));
    munmap(pages, 4 * PIXELS);
  }
  puts("panel tests passed");
}
