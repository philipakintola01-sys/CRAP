import subprocess


class A:
    pass


def safe():
    return 1


def risky(cmd):
    eval("1+1")
    subprocess.run(cmd, shell=True)
    try:
        return 2
    except:
        pass
