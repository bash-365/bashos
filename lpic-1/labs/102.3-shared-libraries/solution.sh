# ldd lists the libraries a program needs, and says "not found" for the ones it cannot load.
ldd /usr/local/bin/greet
echo 'missing_library = libgreet.so.1' >~/answers

find /opt -name 'libgreet*'

# ldconfig adds the directory to the cache, and creates the link libgreet.so.1 beside the file.
echo /opt/greet/lib | sudo tee /etc/ld.so.conf.d/greet.conf
sudo ldconfig
/sbin/ldconfig -p | grep greet

greet
