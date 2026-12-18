# Matriks kerancuan regresi logistik, gabungan 5 lipatan luar. Data: dat/matriks_kerancuan_reglog.dat
load "gnuplot/umum.gp"
set terminal pdfcairo enhanced font "Arial,9" size 14cm,12cm
set output "gbr/matriks_kerancuan.pdf"
unset grid
unset key
kelas = "ace-0.1 ace-0.1-eth-0.1 ace-0.1-eth-0.3 ace-0.1-eth-1 ace-0.3 ace-0.3-eth-0.1 ace-1 ace-1-eth-0.1 air eth-0.1 eth-0.3 eth-1"
set xtics rotate by 45 right
set xtics () ; set ytics ()
do for [i=1:12] { set xtics add (word(kelas,i) i-1); set ytics add (word(kelas,i) i-1) }
set xrange [-0.5:11.5]
set yrange [11.5:-0.5]
set xlabel "Prediksi"
set ylabel "Acuan"
set palette defined (0 "#ffffff", 1 "#9dc3e6", 6 "#1f4e79")
set cbrange [0:6]
set cblabel "Jumlah sampel"
plot "dat/matriks_kerancuan_reglog.dat" matrix with image, \
     "" matrix using 1:2:($3>0 ? sprintf("%d",$3) : "") with labels font "Arial,9"
