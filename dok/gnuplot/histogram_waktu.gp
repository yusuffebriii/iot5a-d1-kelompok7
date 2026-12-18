# Histogram 1000 pengukuran waktu inferensi di ESP32-S3. Data: dat/waktu_inferensi_histogram.dat
load "gnuplot/umum.gp"
set output "gbr/histogram_waktu.pdf"
set xlabel "Waktu inferensi ({/Symbol m}s, kelas selebar 10 {/Symbol m}s)"
set ylabel "Jumlah pengukuran"
set logscale y
set yrange [0.8:*]
set style fill solid 0.8 border lc rgb "#1f4e79"
set boxwidth 9
unset key
plot "dat/waktu_inferensi_histogram.dat" using ($1+5):2 with boxes lc rgb "#1f4e79"
