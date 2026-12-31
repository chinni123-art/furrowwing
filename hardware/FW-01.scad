// FurrowWing FW-01 · modular scouting quadcopter
// Units: mm. +X right in plan view, -Y nose, +Z up. See hardware/README.md.
// A dimensional concept. Envelopes overlap and contain no flight electronics.

// [Configuration]
pod = "thermal"; // [thermal,rgb,multispectral,relay]
part = "assembly"; // [assembly,frame,pod]
explode = 0; // [0:5:120]

// [Envelope]
motor_x = 208; // motor center from the longitudinal axis
motor_y = 188; // motor center from the transverse axis
rotor_r = 140; // nominal radius

// [Render controls]
tone = "all"; // [all,shell,coal,graphite,orange,alloy,glass,iris,lamp]
facets = 40;
$fn = facets;
assert(pod=="thermal" || pod=="rgb" || pod=="multispectral" || pod=="relay",
       "Choose thermal, rgb, multispectral or relay");
assert(part=="assembly" || part=="frame" || part=="pod","Unknown part");
assert(min(motor_x,motor_y)>rotor_r+2, "Adjacent rotor discs intersect or have too little nominal clearance");
assert(rotor_r>=100,"Rotor is too small for the illustrated blade profile");
assert(facets>=16 && explode>=0,"Check render and exploded view settings");

// A separate material selector allows each group to be exported to Blender.
function paint(k) = k=="shell" ? "#F5F1E7" : k=="coal" ? "#151D24" :
    k=="graphite" ? "#3B4650" : k=="orange" ? "#FF5B14" :
    k=="alloy" ? "#AEB9BD" : k=="glass" ? "#0A263B" :
    k=="iris" ? "#317CA4" : "#97F3D8";
module finish(k) { if(tone=="all" || tone==k) color(paint(k)) children(); }

// Rounded planform, flat face. The second profile creates a beveled rim.
module plate(w,l,h,r=3,b=.8) {
    assert(w>2*r && l>2*r && r>b && b>=0 && h>2*b,"Plate proportions");
    hull() for (x=[-1,1],y=[-1,1])
        translate([x*(w/2-r), y*(l/2-r),0]) {
            cylinder(h=h-2*b,r=r,center=true,$fn=16);
            cylinder(h=h,r=r-b,center=true,$fn=16);
        }
}
module link(a,b,r1,r2) {
    d=b-a;
    translate(a) rotate([0,acos(d.z/norm(d)),atan2(d.y,d.x)])
        cylinder(h=norm(d),r1=r1,r2=r2,$fn=24);
}
module across_x() { rotate([0,90,0]) children(); }
module forward() { rotate([90,0,0]) children(); }
module mirrored_x(s) { scale([s,1,1]) children(); }
module bolt(r=1.7) {
    finish("alloy") cylinder(r=r,h=1,$fn=12);
    finish("coal") translate([0,0,.95]) cylinder(r=.56*r,h=.12,$fn=6);
}

// Streamlined central bays. Width at the front is smaller than at the shoulders.
module hull_ribbon(x,y0,y1,z,scale_x=1) {
    for (s=[-1,1],v=[0,1])
        translate([s*(v==0?x*scale_x:x),v==0?y0:y1,z]) cylinder(r=9,h=.15,$fn=16);
}
module fuselage() {
    finish("coal") hull() {
        hull_ribbon(62,-111,103,-11,.79);
        hull_ribbon(62,-111,103,12,.79);
        hull_ribbon(43,-95,87,-29,.85);
    }
    finish("graphite") hull() {
        hull_ribbon(63,-109,104,8,.8);
        hull_ribbon(60,-110,102,17,.79);
    }
    finish("shell") hull() {
        hull_ribbon(60,-110,102,19,.79);
        hull_ribbon(56,-101,95,29,.78);
        hull_ribbon(41,-75,85,42,.89);
    }
    finish("coal") hull() {
        hull_ribbon(60,-109,101,16.5,.79);
        hull_ribbon(59,-110,101,20,.79);
    }
    // Forward service access panel, chevron and recessed seam.
    finish("graphite") translate([0,-36,42.3]) plate(69,80,1.6,8,.45);
    finish("shell") translate([0,-36,43.7]) plate(66,77,2.9,7,1);
    for(s=[-1,1]) mirrored_x(s) {
        finish("orange") translate([0,-58,45.09]) linear_extrude(.48)
            polygon([[0,0],[20,10],[20,17],[0,8]]);
        finish("coal") translate([0,-58,45.09]) linear_extrude(.45)
            polygon([[0,12],[13,18.5],[13,23],[0,16.5]]);
        // Aft louvers, diagonal amber identification marks and collar screws.
        for(i=[0:4]) finish("graphite") translate([42,16+10*i,41.85])
            rotate([0,16,0]) plate(15,4.9,2.2,2,.65);
        finish("orange") translate([45,-39,40.75]) rotate([0,17,0]) plate(6.5,65,2.2,2.5,.6);
        for(y=[-64,-7]) translate([26,y,45.05]) bolt();
        // Side valance.
        finish("shell") translate([66,0,0]) plate(11,81,25,4.3,2.4);
        finish("graphite") translate([71.6,0,0]) across_x() plate(16,68,1.5,6,.5);
        for (i=[0:5]) finish("coal") translate([72.35,-23+i*9,0])
            rotate([20,90,0]) plate(12,4,1.6,1.6,.5);
    }
    // Nose illumination bar and two recessed navigation optics.
    finish("graphite") translate([0,-117,0]) forward() plate(86,21,10,8,2);
    finish("coal") translate([0,-122,0]) forward() plate(79,17,2,8,.65);
    finish("lamp") translate([0,-123.1,0]) cube([26,.7,2],center=true);
    for(s=[-1,1]) translate([s*28,-122,0]) forward() {
        finish("alloy") cylinder(r=6.9,h=1.55);
        finish("glass") translate([0,0,1.45]) cylinder(r=5.9,h=1.2);
        finish("iris") translate([0,0,2.52]) cylinder(r=3,h=.4);
    }
    // Aft battery envelope and GNSS cap.
    finish("coal") translate([0,56,43.7]) plate(67,97,8,8,2);
    finish("graphite") translate([0,56,50]) plate(60,91,12,7,3.2);
    finish("orange") translate([0,87,56]) plate(49,12,4,3,1.5);
    finish("coal") translate([0,87,58]) plate(24,4,.8,1.8,.3);
    finish("coal") translate([0,40,55]) cylinder(r=23,h=4);
    finish("shell") translate([0,40,58]) cylinder(r1=22,r2=19,h=6);
    finish("shell") translate([0,40,63.9]) cylinder(r=19,h=1);
    for(i=[0:3]) finish("lamp") translate([-9+6*i,70,56.2]) cube([3,6,.7],center=true);
    finish("orange") translate([0,110,10]) plate(48,9,12,4,1);
}

module boom(s,t) {
    // Local axis along the boom from shoulder to motor.
    p=[s*47,t*74,1]; d=[s*motor_x,t*motor_y,12]-p;
    L=norm(d);
    translate(p) rotate([0,-asin(d.z/L),atan2(d.y,d.x)]) {
        finish("coal") across_x() cylinder(r=11.5,h=L);
        // Twin longitudinal reinforcement ridges on the carbon tube.
        for (k=[-1,1]) finish("graphite") translate([0,6*k,8.7])
            across_x() cylinder(r=1.55,h=L-12,$fn=12);
        finish("graphite") translate([25,0,0]) plate(79,38,31,11,5.5);
        finish("shell") translate([24,0,13]) plate(73,39,13,12,4.5);
        finish("coal") translate([49,0,0]) across_x() cylinder(r=16,h=17);
        finish("orange") translate([64,0,0]) across_x() cylinder(r=16.2,h=7);
        finish("graphite") translate([71,0,0]) across_x() cylinder(r1=15.8,r2=12.3,h=8);
        for (x=[26,50]) translate([x,0,19.2]) bolt(2.5);
        finish("graphite") translate([L-48,0,0]) across_x() cylinder(r1=12.5,r2=16,h=34);
        finish("orange") translate([L-50,0,0]) across_x() cylinder(r=13.5,h=5.8);
        finish("coal") translate([L-34,0,0]) across_x() cylinder(r=15,h=5);
    }
}
module blade() {
    // Swept two-blade envelope. Chord and twist are visual, not aerodynamic.
    module foil(x,y,c,z,r=1.7) {
        translate([x,y,z]) rotate([11,0,0]) scale([.67,1,.55])
            hull() for (v=[-1,1]) translate([0,v*(c/2-r),0]) sphere(r=r,$fn=10);
    }
    finish("coal") hull(){foil(4,0,12,0,3.5);foil(37,-1,24,0,3.3);foil(72,0,23,.4,2.7);}
    finish("coal") hull(){foil(65,0,23,.4,2.7);foil(100,2,18,.65,2.5);foil(rotor_r-12,5,13,1,2);}
    finish("orange") hull(){foil(rotor_r-13,5,13,1,1.95);foil(rotor_r-3,7,9,1.4,1.45);}
    finish("coal") hull(){foil(rotor_r-6,6.7,10,1.3,1.6);foil(rotor_r-1.1,7.5,7,1.6,1.1);}
}
module motor(s,t) {
    translate([s*motor_x,t*motor_y,12]) {
        finish("graphite") translate([0,0,-18]) cylinder(r1=16,r2=24,h=12);
        finish("coal") translate([0,0,-20]) cylinder(r=14,h=5);
        finish("lamp") translate([0,0,-21.5]) cylinder(r1=10,r2=13,h=3);
        finish("graphite") translate([0,0,-7]) cylinder(r=24,h=18);
        finish("shell") translate([0,0,7]) cylinder(r1=24.1,r2=23,h=6);
        finish("coal") translate([0,0,13]) cylinder(r=20,h=18);
        finish("orange") translate([0,0,16]) cylinder(r=20.55,h=3.4);
        finish("graphite") translate([0,0,29]) cylinder(r1=20,r2=15,h=5);
        for(a=[0:30:330]) finish("graphite") rotate([0,0,a]) translate([19.5,0,24.5])
            cube([2,4,8],center=true);
        finish("alloy") translate([0,0,33]) cylinder(r=7,h=6);
        finish("coal") translate([0,0,36]) cylinder(r=12,h=6);
        finish("graphite") translate([0,0,41.9]) cylinder(r1=10,r2=8,h=3);
        finish("alloy") translate([0,0,44]) cylinder(r=5,h=4,$fn=6);
        a= t<0 ? (s>0? -42 : 5) : (s>0?56 : -15);
        for(f=[0,180]) rotate([0,0,a+f]) scale([1,s*t,1]) translate([0,0,39]) blade();
    }
}
module skids() {
    for(s=[-1,1]) mirrored_x(s) {
        for(t=[-1,1]) {
            a=[46,t*43,-18]; b=[94,t*73,-124];
            finish("coal") link(a,b,7.8,5.8);
            finish("graphite") link(a,a+(b-a)*.27,12,9.4);
            finish("orange") link(a+(b-a)*.24,a+(b-a)*.31,9.6,9);
            finish("graphite") link(b,b+(a-b)*.2,9,7);
            finish("graphite") translate([94,t*73,-124]) forward() cylinder(r=9,h=22,center=true);
            finish("coal") translate([94,t*83,-132]) plate(17,36,7,6,1.8);
            finish("orange") link([94,t*111,-124],[94,t*132,-117],6.7,5.4);
            finish("graphite") link([94,t*129,-118],[94,t*139,-113],5.7,4.8);
        }
        finish("coal") translate([94,0,-124]) forward() cylinder(r=6.6,h=224,center=true);
    }
}

// Mount datum is the midplane of the sliding flange. The shoe slides aft from -Y.
// Asymmetric guide lips key the neck orientation. The orange tab is a latch envelope.
module receiver() {
    finish("graphite") translate([0,0,6.5]) plate(69,64,7,6,1.2);
    for(s=[-1,1]) mirrored_x(s) {
        finish("coal") translate([30,0,-1]) cube([5,60,10],center=true);
        finish("coal") translate([25+.75*s,0,-5]) cube([11-1.5*s,60,3],center=true);
        for(y=[-20,20]) translate([30,y,-6.2]) rotate([180,0,0]) bolt();
    }
    finish("coal") translate([0,29,-1]) cube([58,4,9],center=true);
    finish("orange") translate([34,0,-1]) plate(10,22,8,4,1.5);
}
module shoe() {
    finish("graphite") translate([0,0,0]) cube([53,52,5],center=true);
    finish("graphite") translate([1.5,0,-5]) cube([37,52,5.2],center=true);
    finish("coal") translate([0,0,-9]) plate(67,55,4,5,1);
    finish("orange") translate([0,-28,-9]) cube([29,2,3.5],center=true);
}
module bracket() {
    finish("graphite") translate([0,0,-12.8]) cylinder(r=24,h=2.8);
    finish("orange") translate([0,0,-15]) cylinder(r=21,h=2.8);
    finish("coal") translate([0,0,-17.5]) cylinder(r=24,h=3.1);
    finish("shell") translate([0,0,-21.2]) plate(84,35,9,7,2);
    for(s=[-1,1]) mirrored_x(s) {
        finish("shell") translate([37.5,0,-38.5]) across_x() plate(45,35,9,11,2);
        finish("graphite") translate([31,0,-55]) across_x() cylinder(r=14,h=13);
        finish("orange") translate([43,0,-55]) across_x() cylinder(r=11,h=2);
        finish("coal") translate([44,0,-55]) across_x() cylinder(r=8,h=2);
        translate([46,0,-55]) across_x() bolt(3);
    }
}
module lens(r,height,trim="orange") {
    finish("coal") cylinder(r=r,h=height);
    finish(trim) translate([0,0,height*.4]) cylinder(r=1.02*r,h=height*.3);
    finish("graphite") translate([0,0,height-.3]) cylinder(r1=r,r2=r*.94,h=2);
    finish("coal") translate([0,0,height+1.6]) cylinder(r=r*.87,h=1.5);
    finish("glass") translate([0,0,height+3]) cylinder(r=r*.74,h=.6);
    finish("iris") translate([0,0,height+3.5]) cylinder(r=r*.45,h=.36);
    finish("glass") translate([0,0,height+3.8]) cylinder(r=r*.33,h=.3);
}
module optical(head) {
    bracket();
    translate([0,0,-55]) rotate([head=="rgb"?7:20,0,0]) forward() {
        if(head=="thermal") {
            finish("graphite") plate(64,43,42,8,3);
            finish("coal") translate([0,0,20]) plate(62,41,5,7,1);
            for(s=[-1,1]) for(i=[-2:2])
                finish("coal") translate([s*31.7,i*5,-4]) cube([2,2.5,23],center=true);
            translate([-9,0,22]) lens(18.6,13);
            finish("orange") translate([20,0,23]) plate(11,32,2,4,.6);
            for(y=[-9,0,9]) finish("coal") translate([20,y,23.7]) cylinder(r=3,h=1);
        } else if(head=="rgb") {
            finish("shell") plate(63,42,40,15,6);
            finish("coal") translate([0,0,18]) plate(57,37,8,13,2);
            translate([0,0,21]) lens(16,15,"alloy");
            finish("lamp") translate([21,5,22]) cylinder(r=2.4,h=1);
        }
    }
}
module spectral() {
    finish("graphite") translate([0,0,-30]) plate(75,60,38,8,3);
    translate([0,-8,-47]) rotate([32,0,0]) forward() {
        finish("shell") plate(77,62,36,7,3);
        finish("graphite") translate([0,0,18]) plate(70,55,4,5,1);
        for(p=[[-21,-13],[-21,13],[0,0],[21,13],[21,-13]])
            translate([p.x,p.y,19]) lens(10,6,"alloy");
    }
    for(s=[-1,1]) finish("orange") translate([38*s,0,-26]) cube([3,38,6],center=true);
}
module radio() {
    finish("graphite") translate([0,0,-23]) plate(76,53,26,9,3);
    finish("orange") translate([0,0,-36]) plate(77,54,8,9,1.4);
    finish("shell") translate([0,0,-47]) plate(72,50,17,9,4);
    finish("coal") translate([0,-25,-47]) forward() plate(32,8,4,3,.8);
    for(i=[-1:1]) finish("lamp") translate([i*7,-27,-47]) forward() cylinder(r=1.7,h=1);
    for(s=[-1,1]) mirrored_x(s) {
        finish("alloy") link([36,4,-23],[44,4,-28],6,6);
        finish("coal") link([43,4,-27],[55,4,-72],4.5,3.2);
        finish("orange") link([54,4,-68],[56,4,-76],3.6,3.2);
    }
}

if (part!="pod") {
    fuselage();
    for(s=[-1,1], t=[-1,1]) { boom(s,t); motor(s,t); }
    skids();
    translate([0,-54,-36]) receiver();
}
if (part!="frame") translate([0,-54,-36-explode]) {
    shoe();
    if (pod=="thermal" || pod=="rgb") optical(pod);
    else if (pod=="multispectral") spectral();
    else radio();
}
