#include <fcntl.h>
#include <linux/fb.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>
enum { W = 240, H = 320, ROWS = 120, N = 29, FPS = 24 };
static unsigned char rgb[N][ROWS][W][3];
static int64_t now(void) {
  struct timespec t;
  if (clock_gettime(CLOCK_MONOTONIC, &t))
    _exit(1);
  return (int64_t)t.tv_sec * 1000000 + t.tv_nsec / 1000;
}
static unsigned channel(unsigned value, struct fb_bitfield f) {
  return (value >> (8 - f.length)) << f.offset;
}
static void draw(unsigned char *dst, unsigned stride,
                 struct fb_var_screeninfo *v, int frame) {
  unsigned bytes = v->bits_per_pixel / 8;
  for (unsigned y = 0; y < H; y++) {
    unsigned char *line = dst + y * stride;
    if (y < 100 || y >= 220) {
      memset(line, 0, W * bytes);
      continue;
    }
    for (unsigned x = 0; x < W; x++) {
      unsigned char *p = rgb[frame][y - 100][x];
      unsigned pixel = channel(p[0], v->red) | channel(p[1], v->green) |
                       channel(p[2], v->blue) | channel(255, v->transp);
      memcpy(line + x * bytes, &pixel, bytes);
    }
  }
}
int main(int argc, char **argv) {
  int test = argc == 2 && !strcmp(argv[1], "--test");
  FILE *file = fopen(test ? "fish.rgb" : "/etc/fish/spin.rgb", "rb");
  if (!file || fread(rgb, sizeof rgb, 1, file) != 1)
    return 1;
  fclose(file);
  struct fb_var_screeninfo v = {.xres = W,
                                .yres = H,
                                .yres_virtual = 2 * H,
                                .bits_per_pixel = 16,
                                .red = {11, 5},
                                .green = {5, 6},
                                .blue = {0, 5}};
  struct fb_fix_screeninfo f = {.line_length = W * 2, .smem_len = W * H * 4};
  int fd = -1;
  if (!test) {
    fd = open("/dev/fb0", O_RDWR);
    if (fd < 0 || ioctl(fd, FBIOGET_VSCREENINFO, &v) ||
        ioctl(fd, FBIOGET_FSCREENINFO, &f))
      return 1;
  }
  if (v.xres != W || v.yres != H || v.yres_virtual < 2 * H || v.xoffset ||
      (v.yoffset && v.yoffset != H) ||
      (v.bits_per_pixel != 16 && v.bits_per_pixel != 32) ||
      f.line_length < W * v.bits_per_pixel / 8 || f.line_length > 4096 ||
      f.smem_len < 2 * H * f.line_length)
    return 1;
  struct fb_bitfield fields[] = {v.red, v.green, v.blue, v.transp};
  for (int i = 0; i < 4; i++)
    if (fields[i].length > 8 || fields[i].offset >= 32)
      return 1;
  unsigned page = H * f.line_length;
  unsigned char *buf =
      mmap(NULL, 2 * page, PROT_READ | PROT_WRITE,
           test ? MAP_PRIVATE | MAP_ANONYMOUS : MAP_SHARED, fd, 0);
  if (buf == MAP_FAILED)
    return 1;
  int64_t start = now();
  int count = 0;
  for (int i = 1; i <= N;) {
    v.yoffset = H - v.yoffset;
    draw(buf + (v.yoffset ? page : 0), f.line_length, &v, i % N);
    int64_t left = start + i * 1000000 / FPS - now();
    if (left > 0)
      usleep(left);
    if (!test &&
        (access("/run/v1-abort", F_OK) == 0 || ioctl(fd, FBIOPAN_DISPLAY, &v)))
      return 1;
    count++;
    if (i == N)
      break;
    int next = (unsigned)(now() - start) * FPS / 1000000 + 1;
    i = next > i ? next : i + 1;
    if (i > N)
      i = N;
  }
  if (test)
    printf("%d flips in %lld us\n", count, (long long)(now() - start));
  return 0;
}
