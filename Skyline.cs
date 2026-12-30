// SPDX-License-Identifier: AGPL-3.0-only
using System;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;

// Station insignia and orbital sunrise. Draw once at twice the logical resolution.
static class Skyline {
    static Color ColorOf(string hex) { return (Color)ColorConverter.ConvertFromString("#" + hex); }
    static Brush Ink(string hex) { return new SolidColorBrush(ColorOf(hex)); }

    public static void Paint(Canvas sky) {
        var scene = new DrawingVisual();
        using (var g = scene.RenderOpen()) {
            g.DrawRectangle(new LinearGradientBrush(ColorOf("101C2B"), ColorOf("14294B"), 8), null,
                            new Rect(0, 0, 550, 147));
            var rng = new Random(13);
            for (int i = 0; i < 183; i++) {
                int x = rng.Next(550), y = rng.Next(147);
                if (x < 232 && y > 21 && y < 130) continue;
                double r = i % 12 == 0 ? 1 : .48;
                g.DrawEllipse(Ink(i % 3 == 0 ? "ABBED7" : "607899"), null, new Point(x, y), r, r);
            }
            foreach (Point p in new[] { new Point(265, 41), new Point(463, 31), new Point(226, 115) }) {
                var pen = new Pen(Ink("B3EAFB"), 1);
                g.DrawLine(pen, new Point(p.X - 3, p.Y), new Point(p.X + 3, p.Y));
                g.DrawLine(pen, new Point(p.X, p.Y - 4), new Point(p.X, p.Y + 4));
            }
            var center = new Point(596, 445);
            var planet = new RadialGradientBrush();
            planet.GradientStops.Add(new GradientStop(ColorOf("0D1D38"), .61));
            planet.GradientStops.Add(new GradientStop(ColorOf("1A3967"), .81));
            planet.GradientStops.Add(new GradientStop(ColorOf("226B90"), .87));
            planet.GradientStops.Add(new GradientStop(ColorOf("54DBDF"), .897));
            planet.GradientStops.Add(new GradientStop(ColorOf("C2FFF6"), .9));
            planet.GradientStops.Add(new GradientStop(ColorOf("4CCBD4"), .902));
            planet.GradientStops.Add(new GradientStop(ColorOf("275687"), .92));
            planet.GradientStops.Add(new GradientStop(Colors.Transparent, 1));
            g.DrawEllipse(planet, null, center, 420, 420);
            g.DrawEllipse(null, new Pen(Ink("5387A7"), .6), center, 411, 411);
            g.DrawEllipse(Ink("9FEDE9"), null, new Point(493, 47), 2.5, 2.5);
            g.PushTransform(new TranslateTransform(373, 76));
            g.PushTransform(new RotateTransform(-18));
            Action<int,int,int,int,string> box = (x,y,w,h,c) => g.DrawRectangle(Ink(c), null, new Rect(x,y,w,h));
            box(-89,-2,178,4,"6E8FB0");
            box(-23,-39,4,82,"87A5BD");
            box(-25,-37,8,72,"5D7292");
            box(12,-34,4,59,"B4D3DE");
            box(34,-23,2,20,"ABDBE0");
            box(33,-25,4,3,"FFAF5D");
            for (int side = -1; side <= 1; side += 2) {
                int x = side == 1 ? 45 : -90;
                for (int row = 0; row < 2; row++) {
                    int y = row == 0 ? -22 : 4;
                    box(x,y,45,18,"7AB1C9");
                    box(x+1,y+1,43,16,"122B55");
                    for (int col = 0; col < 7; col++)
                        for (int j = 0; j < 3; j++)
                            box(x+2+6*col,y+2+5*j,5,4,(col+j)%4 == 0 ? "507CB3" : "335D9C");
                }
                box(side == 1 ? 24 : -40,-7,16,14,"88A4BF");
                box(side == 1 ? 24 : -40,-7,16,4,"D3E8EC");
                box(side == 1 ? 24 : -40,3,16,4,"435877");
                box(side == 1 ? 28 : -35,-7,5,12,"E79A53");
            }
            box(-26,-10,52,20,"5F7796");
            box(-26,-10,52,6,"C4DBEA");
            box(-26,-3,52,7,"203452");
            for (int i = -23; i < 23; i+=6) box(i,-1,3,2,"73EBEA");
            box(-10,-22,18,43,"96B3C8");
            box(-10,-22,5,43,"D0E4E9");
            box(4,-22,4,43,"586F90");
            box(-13,-19,24,6,"F8AB57");
            box(-13,13,24,6,"DA824E");
            box(-8,-26,14,4,"537295");
            box(-7,21,12,6,"3D5177");
            box(-5,27,8,3,"84F2EC");
            box(-7,-6,12,12,"2C4761");
            box(-5,-4,8,8,"5DAFBE");
            box(-4,-3,6,6,"B5FFF9");
            box(-24,-41,6,3,"FFA761");
            box(-23,41,4,3,"77E3FB");
            g.Pop();
            g.Pop();
        }
        var bitmap = new RenderTargetBitmap(1100, 294, 192, 192, PixelFormats.Pbgra32);
        bitmap.Render(scene);
        bitmap.Freeze();
        sky.Background = new ImageBrush(bitmap);
    }
}
