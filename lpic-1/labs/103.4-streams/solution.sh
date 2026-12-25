report >~/out.txt 2>~/err.txt

# The order matters: 2>&1 points standard error at where standard output goes at that moment.
report >~/both.txt 2>&1

# Without -a, tee overwrites the file.
report | tee -a ~/history.txt

# -d '\n' makes a line one argument. By default xargs also splits at spaces.
mkdir -p ~/made
cd ~/made
xargs -d '\n' touch <~/names.txt
ls -l
