sudo mkdir -p /etc/X11/xorg.conf.d
sudo tee /etc/X11/xorg.conf.d/00-keyboard.conf <<'END'
Section "InputClass"
    Identifier "all keyboards"
    MatchIsKeyboard "on"
    Option "XkbLayout" "de"
EndSection
END

# xhost lets in everyone on that host. xauth and `ssh -X` work with a secret instead, and are safer.
cat >~/answers <<'END'
display = rocky:0.1
allow_host = xhost +rocky
error_file = ~/.xsession-errors
END
