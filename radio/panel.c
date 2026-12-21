#include <fcntl.h>
#include <linux/fb.h>
#include <linux/input.h>
#include <sound/asound.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

int hardware_info(void) {
  setbuf(stdout, NULL);
  struct fb_var_screeninfo v;
  struct fb_fix_screeninfo f;
  int fb = open("/dev/fb0", O_RDONLY);
  if (fb < 0 || ioctl(fb, FBIOGET_VSCREENINFO, &v) ||
      ioctl(fb, FBIOGET_FSCREENINFO, &f))
    return -1;
  printf("fb %ux%u offset %u %u stride %u len %u RGB %u:%u %u:%u %u:%u\n",
         v.xres, v.yres, v.xoffset, v.yoffset, f.line_length, f.smem_len,
         v.red.offset, v.red.length, v.green.offset, v.green.length,
         v.blue.offset, v.blue.length);
  close(fb);
  for (int i = 0; i < 32; i++) {
    char path[64];
    snprintf(path, sizeof path, "/dev/input/event%d", i);
    int fd = open(path, O_RDONLY | O_NONBLOCK);
    if (fd < 0)
      continue;
    char name[128] = {0};
    if (ioctl(fd, EVIOCGNAME(sizeof name), name) > 0) {
      printf("%s %s", path, name);
      for (int a = 0; a < ABS_CNT; a++) {
        struct input_absinfo info;
        if (!ioctl(fd, EVIOCGABS(a), &info) && info.maximum > info.minimum)
          printf(" abs%d=%d..%d", a, info.minimum, info.maximum);
      }
      puts("");
    }
    close(fd);
  }
  int ctl = open("/dev/snd/controlC0", O_RDONLY);
  if (ctl < 0)
    return -1;
  for (int n = 0; n < 2; n++) {
    struct snd_pcm_info p = {.device = n, .stream = SNDRV_PCM_STREAM_PLAYBACK};
    if (ioctl(ctl, SNDRV_CTL_IOCTL_PCM_INFO, &p))
      perror("pcm");
    else
      printf("pcm%d %s %s available %u/%u\n", n, p.id, p.name,
             p.subdevices_avail, p.subdevices_count);
  }
  close(ctl);
  return 0;
}

#include <poll.h>
#include <stdint.h>
#include <sys/mman.h>

#define PIXELS (240 * 320)
static int display = -1;
static struct pollfd inputs[2] = {{-1, POLLIN, 0}, {-1, POLLIN, 0}};
static struct fb_var_screeninfo mode;
static uint16_t *pages, original[PIXELS], drawn[PIXELS];
static int showing;

static int pan(unsigned y) {
  struct fb_var_screeninfo v = mode;
  v.yoffset = y;
  return ioctl(display, FBIOPAN_DISPLAY, &v);
}
static uint16_t *back(void) { return pages + (mode.yoffset ? 0 : PIXELS); }
static int on_page(unsigned y) {
  struct fb_var_screeninfo now;
  return !ioctl(display, FBIOGET_VSCREENINFO, &now) && now.yoffset == y;
}
int panel_close(void) {
  int rc = 0;
  if (pages) {
    if (showing && on_page(320 - mode.yoffset))
      rc = pan(mode.yoffset);
    if (showing && !on_page(mode.yoffset))
      rc = -1;
    if (!rc && on_page(mode.yoffset) && !memcmp(back(), drawn, sizeof drawn))
      memcpy(back(), original, sizeof original);
    // If the driver refuses the page switch, remove our own frame only.
    // Keep reporting failure because the original offset is still inactive.
    if (rc && on_page(320 - mode.yoffset) &&
        !memcmp(back(), drawn, sizeof drawn))
      memcpy(back(), pages + (mode.yoffset ? PIXELS : 0), sizeof drawn);
    munmap(pages, PIXELS * 4);
    pages = NULL;
  }
  if (display >= 0)
    close(display);
  for (int i = 0; i < 2; i++)
    if (inputs[i].fd >= 0)
      close(inputs[i].fd);
  return rc;
}
int panel_open(void) {
  struct fb_fix_screeninfo f;
  display = open("/dev/fb0", O_RDWR);
  if (display < 0 || ioctl(display, FBIOGET_VSCREENINFO, &mode) ||
      ioctl(display, FBIOGET_FSCREENINFO, &f))
    return -1;
  if (mode.xres != 240 || mode.yres != 320 || mode.xoffset ||
      (mode.yoffset != 0 && mode.yoffset != 320) || mode.bits_per_pixel != 16 ||
      mode.yres_virtual != 640 || f.line_length != 480 ||
      f.smem_len < PIXELS * 4 || mode.red.offset != 11 ||
      mode.green.offset != 5 || mode.blue.offset != 0 || mode.red.length != 5 ||
      mode.green.length != 6 || mode.blue.length != 5)
    return -1;
  for (int i = 0; i < 32; i++) {
    char path[64], name[128] = {0};
    snprintf(path, sizeof path, "/dev/input/event%d", i);
    int fd = open(path, O_RDONLY | O_NONBLOCK);
    if (fd < 0)
      continue;
    ioctl(fd, EVIOCGNAME(sizeof name), name);
    int which = !strcmp(name, "hyn_ts")              ? 0
                : !strcmp(name, "V1 media controls") ? 1
                                                     : -1;
    if (which < 0) {
      close(fd);
      continue;
    }
    if (inputs[which].fd >= 0 || ioctl(fd, EVIOCGRAB, 1)) {
      close(fd);
      return -1;
    }
    inputs[which].fd = fd;
  }
  if (inputs[0].fd < 0 || inputs[1].fd < 0)
    return -1;
  void *p =
      mmap(NULL, PIXELS * 4, PROT_READ | PROT_WRITE, MAP_SHARED, display, 0);
  if (p == MAP_FAILED)
    return -1;
  pages = p;
  memcpy(original, back(), sizeof original);
  return 0;
}
int panel_draw(const unsigned char *rgb) {
  if (showing &&
      (!on_page(320 - mode.yoffset) || memcmp(back(), drawn, sizeof drawn)))
    return -1;
  if (!showing &&
      (!on_page(mode.yoffset) || memcmp(back(), original, sizeof original)))
    return -1;
  for (int i = 0; i < PIXELS; i++, rgb += 3)
    drawn[i] = (rgb[0] >> 3) << 11 | (rgb[1] >> 2) << 5 | (rgb[2] >> 3);
  memcpy(back(), drawn, sizeof drawn);
  if (pan(320 - mode.yoffset))
    return -1;
  showing = 1;
  return on_page(320 - mode.yoffset) && !memcmp(back(), drawn, sizeof drawn)
             ? 0
             : -1;
}
int panel_event(int *x, int *y) {
  static int tx = -1, ty = -1, down, dirty;
  if (!on_page(320 - mode.yoffset))
    return -1;
  int rc = poll(inputs, 2, 50);
  if (rc <= 0)
    return rc;
  for (int i = 0; i < 2; i++) {
    if (!inputs[i].revents)
      continue;
    struct input_event e;
    if (read(inputs[i].fd, &e, sizeof e) != sizeof e)
      return -1;
    if (i && e.type == EV_KEY && e.value == 1) {
      switch (e.code) {
      case KEY_NEXTSONG:
        return 1;
      case KEY_PREVIOUSSONG:
        return 2;
      case KEY_PLAYPAUSE:
        return 3;
      case KEY_VOLUMEUP:
        return 4;
      case KEY_VOLUMEDOWN:
        return 5;
      }
    }
    if (i)
      continue;
    if (e.type == EV_KEY && e.code == BTN_TOUCH)
      down = e.value;
    if (e.type == EV_ABS) {
      if (e.code == ABS_MT_POSITION_X) {
        tx = e.value;
        dirty = 1;
      }
      if (e.code == ABS_MT_POSITION_Y) {
        ty = e.value;
        dirty = 1;
      }
      if (e.code == ABS_MT_TRACKING_ID)
        down = e.value >= 0;
    }
    if (e.type == EV_SYN && e.code == SYN_DROPPED)
      return -1;
    if (e.type == EV_SYN && e.code == SYN_REPORT) {
      if (!down) {
        dirty = 0;
        return 7;
      }
      if (dirty && tx >= 0 && ty >= 0) {
        dirty = 0;
        *x = tx;
        *y = ty;
        return 6;
      }
    }
  }
  return 0;
}
void panel_snapshot(void) {
  // Export only the test frame, never the owner's HiBy screen.
  uint16_t *copy = malloc(sizeof drawn);
  if (!copy)
    return;
  memcpy(copy, back(), sizeof drawn);
  if (!memcmp(copy, drawn, sizeof drawn)) {
    printf("RGB565 ");
    for (int i = 0; i < PIXELS;) {
      int n = 1;
      while (i + n < PIXELS && copy[i + n] == copy[i] && n < 65535)
        n++;
      printf("%04x%04x", n, copy[i]);
      i += n;
    }
    puts("");
    fflush(stdout);
  }
  free(copy);
}
