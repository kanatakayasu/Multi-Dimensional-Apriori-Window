$pdf_mode = 3;
$out_dir = 'out';
$latex = 'platex -kanji=utf8 -interaction=nonstopmode -halt-on-error -file-line-error %O %S';
$bibtex = 'pbibtex -kanji=utf8 %O %S';
$dvipdf = 'dvipdfmx %O -o %D %S';

use Cwd qw(abs_path);
$ENV{'TEXINPUTS'} = abs_path('../template/jsai_sig-1_0_0') . ':' . ($ENV{'TEXINPUTS'} // '');
$ENV{'BIBINPUTS'} = abs_path('.') . ':' . ($ENV{'BIBINPUTS'} // '');
