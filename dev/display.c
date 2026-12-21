// V1 RGB565 visible page only. Reject transitions and unsupported layouts.
#include <fcntl.h>
#include <linux/fb.h>
#include <linux/input.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>
#define N (240*320)
static uint16_t shot[N];
static int capture(void) {
    int fd = open("/dev/fb0", O_RDONLY);
    struct fb_var_screeninfo v, after;
    struct fb_fix_screeninfo f;
    if (fd < 0 || ioctl(fd,FBIOGET_VSCREENINFO,&v) || ioctl(fd,FBIOGET_FSCREENINFO,&f)
        || v.xres != 240 || v.yres != 320 || v.xoffset || v.yres_virtual != 640
        || (v.yoffset != 0 && v.yoffset != 320) || v.bits_per_pixel != 16
        || f.line_length != 480 || f.smem_len < 4*N || v.red.offset != 11
        || v.green.offset != 5 || v.blue.offset) return 1;
    uint16_t *pages = mmap(NULL,4*N,PROT_READ,MAP_SHARED,fd,0);
    if (pages == MAP_FAILED) return 2;
    uint16_t *page = pages+240*v.yoffset;
    memcpy(shot,page,sizeof shot);
    int rc = ioctl(fd,FBIOGET_VSCREENINFO,&after) || after.yoffset != v.yoffset
             || memcmp(shot,page,sizeof shot);
    munmap(pages,4*N);
    close(fd);
    return rc;
}
struct action { const char *name; uint32_t screen; int x, y, end; };
#include "menu.h"

static int emit(int fd,int type,int code,int val) {
    struct input_event ev = {.type=type,.code=code,.value=val};
    return write(fd,&ev,sizeof ev) != sizeof ev;
}
static int gesture(const struct action *a) {
    int fd = open("/dev/input/event1", O_RDWR);
    struct input_absinfo x,y,id;
    char name[64]={0};
    if(fd<0 || ioctl(fd, EVIOCGNAME(sizeof name),name)<0 || strcmp(name,"hyn_ts") ||
       ioctl(fd,EVIOCGABS(ABS_MT_POSITION_X),&x) || ioctl(fd,EVIOCGABS(ABS_MT_POSITION_Y),&y) ||
       ioctl(fd,EVIOCGABS(ABS_MT_TRACKING_ID),&id))
        return 2;
    printf("axes %d..%d %d..%d id %d\n",x.minimum,x.maximum,y.minimum,y.maximum,id.value);
    if(x.minimum || y.minimum || x.maximum!=720 ||
       y.maximum!=1280) return 3;
    unsigned long keys[KEY_MAX/(8*sizeof(long))+1] = {0};
    if(ioctl(fd,EVIOCGKEY(sizeof keys),keys)<0 ||
       (keys[BTN_TOUCH/32] & (1ul<<(BTN_TOUCH%32)))) return 4;
    if(capture()) return 6;
    uint32_t hash=2166136261u;
    for(size_t i=30*480;i<sizeof shot;i++)
        hash=(hash^((uint8_t*)shot)[i])*16777619u;
    if(hash!=a->screen) return 7;
    int steps=a->y==a->end?0:16;
    int rc=0;
    for(int i=0;i<=steps && !rc;i++) {
        int py=steps ? a->y+(a->end-a->y)*i/steps : a->y;
        rc=emit(fd,EV_ABS,ABS_MT_TRACKING_ID,1) || emit(fd,EV_ABS,ABS_MT_TOUCH_MAJOR,5)
           || emit(fd,EV_ABS,ABS_MT_POSITION_X,a->x) || emit(fd,EV_ABS,ABS_MT_POSITION_Y,py)
           || emit(fd,EV_KEY,BTN_TOUCH,1) || emit(fd,EV_SYN,SYN_MT_REPORT,0) || emit(fd,EV_SYN,SYN_REPORT,0);
        usleep(steps?18000:85000);
    }
    rc |= emit(fd,EV_SYN,SYN_MT_REPORT,0);
    rc |= emit(fd,EV_KEY,BTN_TOUCH,0);
    rc |= emit(fd,EV_SYN,SYN_REPORT,0);
    close(fd);
    return rc;
}

int main(int argc, char **argv) {
    if (argc == 2) {
        for (size_t i=0; i<sizeof actions/sizeof actions[0]; i++) {
            if (strcmp(argv[1], actions[i].name)) continue;
            int rc = gesture(&actions[i]);
            printf("result %d\n",rc);
            return rc;
        }
    }
    if (argc != 1 || capture()) return 1;
    for (int i=0; i<N;) {
        int n=1;
        while (i+n<N && n<65535 && shot[i+n]==shot[i]) n++;
        printf("%04x%04x",n,shot[i]);
        i+=n;
    }
    puts("");
    return 0;
}
