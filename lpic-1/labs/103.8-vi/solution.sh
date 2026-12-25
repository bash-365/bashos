# In vi you would type:
#   /^DELETE  Enter  dd      find the line and delete it
#   gg yy G p                copy the first line, go to the end, put it there
#   :%s/colour/color/g       % means every line, g every match in a line
#   /Dear  Enter  o          open a line below, then type Welcome back. and press Esc
#   ZZ                       save and quit
# The same as commands, so that this script can run it:
vi -es -c '/^DELETE/d' -c '1y' -c '$put' -c '%s/colour/color/g' -c '/^Dear/put =\"Welcome back.\"' -c 'wq' ~/letter.txt
cat ~/letter.txt

echo 'export EDITOR=vi' >>~/.profile
