$pdf_mode = 5;
$out_dir = 'out';
$xelatex = 'xelatex -interaction=nonstopmode -halt-on-error -file-line-error %O %S';

# BibTeX runs in out/, so resolve the shared database directory before that.
use Cwd qw(abs_path);
$ENV{'BIBINPUTS'} = abs_path('../research') . ':' . ($ENV{'BIBINPUTS'} // '');
