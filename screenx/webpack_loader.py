from webpack_loader.loader import WebpackLoader

class MyLoader(WebpackLoader):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        print("init")
