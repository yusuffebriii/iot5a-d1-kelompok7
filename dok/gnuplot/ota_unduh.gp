# Kemajuan unduhan OTA pada uji I3 dan I4. Data: dat/ota_unduh.dat
load "gnuplot/umum.gp"
set output "gbr/ota_unduh.pdf"
set xlabel "Detik sejak status DOWNLOADING"
set ylabel "Potongan diterima (2048 byte)"
set yrange [0:620]
set key bottom right
plot "dat/ota_unduh.dat" index 0 using 1:2 ls 1 with linespoints title "I3: 0.1.0 {/Symbol \256} 1.1.0", \
     "" index 1 using 1:2 ls 2 with linespoints title "I4: 1.1.0 {/Symbol \256} 1.2.0-failtest", \
     595 ls 9 title "595 potongan (firmware utuh)"
