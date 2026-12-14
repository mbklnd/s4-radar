uniform vec2 resolution;
uniform float time, amplitude, energy;
uniform float param1,param2,param3,param4,param5,param6,param7,param8;
uniform float param9,param10,param11,param12,param13,param14,param15,param16;
in vec2 uv;
out vec4 color;

float aa;

float lineInk(float distance, float thickness) {
    return 1.0-smoothstep(thickness-aa*.6,thickness+aa*.6,distance);
}


// Four by seven masks. Each hex digit is one row, top to bottom.
float ink(vec2 p, int mask) {
    ivec2 q=ivec2(floor(p*.5));
    if (q.x<0 || q.x>=4 || q.y<0 || q.y>=7) return 0.;
    return float((mask >> (q.y*4+3-q.x)) & 1);
}
int numeral(int n) {
    if (n<5) {
        if (n==0) return 0x6999996;
        if (n==1) return 0x2622227;
        if (n==2) return 0x691248f;
        if (n==3) return 0xe11611e;
        return 0x1359f11;
    }
    if (n==5) return 0xf88e11e;
    if (n==6) return 0x688e996;
    if (n==7) return 0xf112244;
    if (n==8) return 0x6996996;
    return 0x6997116;
}
float figure(vec2 p,int n) {
    if(p.y<0. || p.y>=14. || p.x<0. || p.x>=18.) return 0.;
    if (p.x<10.) return n>=10 ? ink(p,0x2622227) : 0.;
    return ink(p-vec2(10.,0.),numeral(n%10));
}

int nameMask(int row,int i) {
    if(row==0) return i==0 ? 0x99aca99 : i==1 ? 0x7222227 : i==2 ? 0x7888887 : i==3 ? 0x99aca99 : 0; // KICK
    if(row==1) return i==0 ? 0x788611e : i==1 ? 0x9ddbb99 : i==2 ? 0x699f999 : i==3 ? 0xe99ea99 : i==4 ? 0xf88e88f : 0; // SNARE
    if(row==2) return i==0 ? 0x7888887 : i==1 ? 0x888888f : i==2 ? 0x6999996 : i==3 ? 0x788611e : i==4 ? 0xf88e88f : i==5 ? 0xe99999e : 0; // CLOSED
    if(row==3) return i==0 ? 0x6999996 : i==1 ? 0xe99e888 : i==2 ? 0xf88e88f : i==3 ? 0x9ddbb99 : 0; // OPEN
    if(row==4) return i==0 ? 0xe99ea99 : i==1 ? 0x7222227 : i==2 ? 0x9ff9999 : 0; // RIM
    if(row==5) return i==0 ? 0x9ff9999 : i==1 ? 0xf88e88f : i==2 ? 0xf666666 : i==3 ? 0x699f999 : i==4 ? 0x888888f : 0; // METAL
    return 0;
}

int setting(float f,int high) {
    return clamp(int(floor(f+.5)),0,high);
}

int spanFor(int key, int row) {
    if (key < 16) return 16-key;
    if (key < 31) return row%2==1 ? 31-key : 16;
    return row%2==0 ? 46-key : 16;
}
void main() {
    vec2 p=uv*vec2(960.,315.);
    aa=315./max(1.,resolution.y);
    int row=clamp(int(floor((274.-p.y)/43.)),0,5);
    // Each lane packs hit choice, rotation choice and its two Auto values.
    vec4 lane=row==0 ? vec4(param1,param9,4.,0.) :
              row==1 ? vec4(param2,param10,2.,4.) :
              row==2 ? vec4(param3,param11,7.,2.) :
              row==3 ? vec4(param4,param12,2.,6.) :
              row==4 ? vec4(param5,param13,3.,3.) : vec4(param6,param14,1.,11.);
    int hit=setting(lane.x,17), rot=setting(lane.y,16);
    int n=spanFor(setting(row<2 ? param7 : row<4 ? param8 : param15,45), row);
    int count=min(hit==0 ? int(lane.z) : hit-1,n);
    int turn=(rot==0 ? int(lane.w) : rot-1)%n;
    float decay=clamp(param16*.01,0.,1.);
    float y=251.-43.*float(row);
    float yo=p.y-y;
    float a=sqrt(clamp(amplitude,0.,1.));
    float e=sqrt(clamp(energy*2.5,0.,1.));
    float c=.014;
    // A single complete Euclidean cycle per row, with the wrap point marked.
    float x0=150.;
    float gap=42.;
    int cell=int(floor((p.x-x0)/gap));
    float x=p.x-x0-(float(cell)+.5)*gap;
    if(cell>=0 && cell<16) {
        float bar=lineInk(abs(x+.5*gap),.54);
        if(p.y>13. && p.y<277.)
            c=max(c,bar*(cell%4==0?.27:.074));
        if(cell%4==0) c=max(c,figure(p-vec2(x0+gap*float(cell)+2.,284.),cell/4+1)*.8);
        if(abs(yo)<19. && cell<n) {
            c=max(c,.43*lineInk(abs(yo),.54)*lineInk(abs(x),2.8));
            int phase=(cell+n-turn)%n;
            if((phase*count)%n<count) {
                float v=phase==0 ? 1. : phase%4==0 ? .81 : .65;
                float h=(8.+6.*e+1.6*a)*v;
                float w=(row==2 ? 6. : row==4 ? 8. : 13.)*(.64+.66*decay);
                float fade=exp(-max(0.,x+w)*(.035+.012*float(row))*(1.85-1.55*decay));
                float edge=(abs(x)<w ? 1. : 0.);
                float wave=cos((x+w)*(.32+.085*float(row)));
                float line=lineInk(abs(yo),h*fade*(.78+.22*wave));
                c=max(c,edge*line*v*(.86+.14*a));
                if(phase==0) c=max(c,lineInk(abs(yo-15.5),.85)*lineInk(abs(x),w)*.91);
            }
        }
        if(cell==n-1 && abs(yo)<16.) c=max(c,lineInk(abs(x-gap*.5+1.6),.76)*.67);
    }

    if (abs(yo)<7.) {
        if (p.x<122.) {
            int i=int(floor((p.x-20.)/12.));
            vec2 q=vec2(p.x-20.-12.*float(i),yo+7.);
            c=max(c,ink(q,nameMask(row,i))*(count==0 ? .39 : .92));
        } else if (p.x>=840.) {
            int val=p.x<865. ? count : p.x<901. ? n : turn;
            float base=p.x<865. ? 843. : p.x<901. ? 876. : 915.;
            c=max(c,figure(vec2(p.x-base,yo+7.),val)*(p.x>=865. && p.x<901. ? .74 : .94));
            c=max(c,ink(vec2(p.x-865.,yo+7.),0x1124488)*.45);
        }
    }
    c=max(c,lineInk(abs(p.y-291.),.78)*lineInk(abs(p.x-925.),9.)*.8);
    c=max(c,lineInk(abs(abs(p.y-291.)+p.x-935.),.86)*lineInk(abs(p.x-932.),3.)*.8);
    // Visual tail length mirrors Decay. The whole envelope pulses with audio.
    if (p.x>=20. && p.x<128. && p.y>277.) {
        float t=(p.x-20.)/108.;
        float h=(12.+8.*e)*exp(-t*(7.5-6.1*decay));
        c=max(c,.31*lineInk(abs(p.y-282.),.63));
        c=max(c,(.86+.14*a)*lineInk(abs(p.y-282.-h),1.1));
    }
    color=vec4(vec3(c),1.);
}
