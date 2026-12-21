use strict;
use JSON::PP;
my $p=JSON::PP->new->allow_nonref;
while (<STDIN>) {
  chomp;
  print(eval { $p->decode($_); 1 } ? '1' : '0');
}
