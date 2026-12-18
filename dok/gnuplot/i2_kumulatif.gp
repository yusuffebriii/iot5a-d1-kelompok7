# Jumlah pesan kumulatif selama jendela uji I2. Data: dat/i2_kumulatif.dat
load "gnuplot/umum.gp"
set output "gbr/i2_kumulatif.pdf"
set xlabel "Menit sejak awal jendela I2"
set ylabel "Pesan inference kumulatif"
set y2label "Pesan health kumulatif"
set ytics nomirror
set y2tics
set xrange [0:33]
set key top left
plot "dat/i2_kumulatif.dat" using 1:2 ls 1 with lines title "inference diantrekan", \
     "" using 1:3 ls 2 dt 2 with lines title "inference dikonfirmasi broker (PUBACK)", \
     "" using 1:6 axes x1y2 ls 3 with steps title "health dikonfirmasi (sumbu kanan)"
