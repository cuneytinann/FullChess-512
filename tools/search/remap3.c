// remap3.c: iki kişilik alma dönüşümünden sonraki x = tür ^ 4 (P5 N1 B7 R6 Q2) değerlerini değer sırasına
// (P < N < B < R < Q, pozitif) çeviren en kısa AL komut dizisi (yalnız AL: 1 derinlikte AH yön sayacı).
// Sonuç: 2 komutla yok; 3 komut (6 bayt), örn. xor al,2; add al,2; xor al,0x4d -> 0x44 0x48 0x4A 0x4B 0x4F.
// Derleme: gcc -O2 remap3.c -o remap3 ; ./remap3
// remap x = t^4 (P5 N1 B7 R6 Q2) to increasing P<N<B<R<Q, positive <0x80, AL-only ops, up to 3 ops (BFS dedup)
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef struct {int kind,imm,cost;} U;
static U us[2000]; static int nus=0;
static int uap(int a,U*u){ int k=u->kind,c=u->imm;
  switch(k){ case 0: return (a+c)&255; case 1: return (a^c); case 2: return a|c; case 3: return a&c; case 4: return (-a)&255; case 5: return (~a)&255;
   case 6: return (a<<c)&255; case 7: return a>>c; case 8: return ((int8_t)a>>c)&255; case 9: return ((a<<c)|(a>>(8-c)))&255; case 10: return ((a>>c)|(a<<(8-c)))&255; }
  return a; }
static const char*un[]={"add","xor","or","and","neg","not","shl","shr","sar","rol","ror"};
static int ordered(int*v){ for(int r=0;r<5;r++){ if(v[r]<=0||v[r]>=128) return 0; if(r&&v[r]<=v[r-1]) return 0;} return 1; }
int main(){
  for(int k=0;k<4;k++) for(int c=0;c<256;c++){ us[nus].kind=k; us[nus].imm=c; us[nus].cost=2; nus++; }
  us[nus].kind=4; us[nus].cost=2; nus++; us[nus].kind=5; us[nus].cost=2; nus++;
  for(int k=6;k<=10;k++) for(int c=1;c<=7;c++){ us[nus].kind=k; us[nus].imm=c; us[nus].cost=(c==1)?2:3; nus++; }
  int x0[5]={5,1,7,6,2}; // P N B R Q
  static unsigned char seen[1<<24];
  int best=99; long n=0;
  for(int a=0;a<nus;a++){ int v1[5]; for(int r=0;r<5;r++) v1[r]=uap(x0[r],&us[a]);
    if(ordered(v1)&&us[a].cost<best){best=us[a].cost; printf("[%d] %s %d\n",best,un[us[a].kind],us[a].imm);}
    unsigned h1=(v1[0]*31+v1[1])*31+v1[2]; h1=(h1*31+v1[3])*31+v1[4]; h1&=0xffffff; if(seen[h1]&1) continue; seen[h1]|=1;
    for(int b=0;b<nus;b++){ int v2[5]; for(int r=0;r<5;r++) v2[r]=uap(v1[r],&us[b]);
      int c2=us[a].cost+us[b].cost;
      if(ordered(v2)&&c2<=best){best=c2; printf("[%d] %s %d; %s %d -> %d %d %d %d %d\n",c2,un[us[a].kind],us[a].imm,un[us[b].kind],us[b].imm,v2[0],v2[1],v2[2],v2[3],v2[4]);}
      unsigned h2=(v2[0]*131+v2[1])*131+v2[2]; h2=(h2*131+v2[3])*131+v2[4]; h2&=0xffffff; if(seen[h2]&2) continue; seen[h2]|=2;
      for(int c=0;c<nus;c++){ int v3[5]; for(int r=0;r<5;r++) v3[r]=uap(v2[r],&us[c]);
        int c3=c2+us[c].cost; if(c3>best) continue;
        if(ordered(v3)){ best=c3; printf("[%d] %s %d; %s %d; %s %d -> %d %d %d %d %d\n",c3,un[us[a].kind],us[a].imm,un[us[b].kind],us[b].imm,un[us[c].kind],us[c].imm,v3[0],v3[1],v3[2],v3[3],v3[4]); fflush(stdout); n++; if(n>20) return 0; }
      } } }
  printf("best %d\n",best);
}
