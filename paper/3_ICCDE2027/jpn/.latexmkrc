$pdf_mode = 5;
$out_dir = 'out';
$xelatex = 'xelatex -interaction=nonstopmode -halt-on-error -file-line-error %O %S';

# Resolve the pinned class, bibliography style and shared references from out/.
use Cwd qw(abs_path);
$ENV{'TEXINPUTS'} = abs_path('../style') . ':' . ($ENV{'TEXINPUTS'} // '');
$ENV{'BSTINPUTS'} = abs_path('../style') . ':' . ($ENV{'BSTINPUTS'} // '');
$ENV{'BIBINPUTS'} = abs_path('.') . ':' . abs_path('../research') . ':' . ($ENV{'BIBINPUTS'} // '');
