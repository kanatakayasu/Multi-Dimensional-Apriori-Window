#!/usr/bin/env perl

# LaTeX
# $latex = 'platex -synctex=1 -halt-on-error -file-line-error %O %S'; # vscodeでオプションを定義しても良い
$latex = 'platex %O %S'; # vscodeでオプションを定義している場合はこちら
$max_repeat = 5;
$out_dir = 'out';

# BibTeX
# Some TeX Live installations only expose Japanese styles when kpsewhich is
# called as pbibtex; BibTeX's style lookup can otherwise miss junsrt.bst.
use File::Basename qw(dirname);
my $junsrt = `kpsewhich -progname=pbibtex junsrt.bst`;
chomp $junsrt;
if ($junsrt && -f $junsrt) {
    my $separator = ($^O eq 'MSWin32') ? ';' : ':';
    $ENV{'BSTINPUTS'} = dirname($junsrt) . $separator . ($ENV{'BSTINPUTS'} // '');
}
$bibtex = 'pbibtex %O %S';
$biber = 'biber --bblencoding=utf8 -u -U --output_safechars %O %S';

# index
$makeindex = 'mendex %O -o %D %S';

# DVI / PDF
$dvipdf = 'dvipdfmx %O -o %D %S';
$pdf_mode = 3;

# preview
$pvc_view_file_via_temporary = 0;
if ($^O eq 'linux') {
    $dvi_previewer = "xdg-open %S";
    $pdf_previewer = "xdg-open %S";
} elsif ($^O eq 'darwin') {
    $dvi_previewer = "open %S";
    $pdf_previewer = "open %S";
} else {
    $dvi_previewer = "start %S";
    $pdf_previewer = "start %S";
}

# clean up
$clean_full_ext = "%R.synctex.gz"
