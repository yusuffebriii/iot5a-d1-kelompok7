# umum.gp -- pengaturan bersama, dimuat setiap skrip gambar.
# Jalankan dari folder dok:  gnuplot gnuplot/skor_per_lipatan.gp
set terminal pdfcairo enhanced font "Helvetica,10" size 14cm,8cm
set datafile commentschars "#"
set border lw 1
set grid ytics lc rgb "#dddddd" lw 1 dt 1
set key top left box opaque
set style line 1 lc rgb "#1f4e79" lw 2 pt 7 ps 0.8
set style line 2 lc rgb "#c55a11" lw 2 pt 5 ps 0.8
set style line 3 lc rgb "#7f7f7f" lw 2 pt 9 ps 0.8
set style line 9 lc rgb "#a50021" lw 1.5 dt 2
