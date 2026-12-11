# CDF empiris waktu inferensi di ESP32-S3 (1000 pengukuran). Data: dat/waktu_inferensi_cdf.dat
# CDF dihitung di tools/buat_dat_laporan.py, bukan di sini.
load "gnuplot/umum.gp"
set output "gbr/waktu_inferensi.pdf"
set xlabel "Waktu inferensi ({/Symbol m}s)"
set ylabel "Proporsi kumulatif"
set yrange [0:1.02]
set key bottom right
plot "dat/waktu_inferensi_cdf.dat" using 1:2 ls 1 with steps title "CDF empiris"
