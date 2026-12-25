cd ~/app
# Without -n, ln would follow the old link and create the new one inside releases/v1.
ln -sfn releases/v2 current
ls -l current

ln notes.txt backup/notes.txt

# Hard links to one file share its inode number, the first column of ls -li.
ls -li config.ini
echo "other_name = $(find ~/app -samefile config.ini ! -name config.ini)" >~/answers

# -xtype looks at what a link points to. If that is still a link, it leads nowhere.
find links -xtype l -print -delete
