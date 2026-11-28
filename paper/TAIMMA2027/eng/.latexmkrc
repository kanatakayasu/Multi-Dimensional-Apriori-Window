$pdf_mode = 1;
$out_dir = 'out';
$pdflatex = 'pdflatex -interaction=nonstopmode -halt-on-error -file-line-error %O %S';

# BibTeX runs in out/, so resolve the shared database directory before that.
use Cwd qw(abs_path);
$ENV{'BIBINPUTS'} = abs_path('../research') . ':' . ($ENV{'BIBINPUTS'} // '');
