original /home/student/.bashrc /home/student/.profile
rm -f "${S:?}"/{.bash_profile,.bash_login,.selected_editor,.letter.txt.swp}
cat >"$S/letter.txt" <<'END'
The color letter
Dear reader,
DELETE this line
the colour of the sky is a colour
that no other colour matches.
END
chown student: "$S/letter.txt"
