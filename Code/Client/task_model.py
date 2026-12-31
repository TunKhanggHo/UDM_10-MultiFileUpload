class File:
        def __init__(self, file_name, file_size):
                self.file_name = file_name
                self.file_size = file_size
                self.status = "chờ"
                self.progress = 0
                self.speed = 0

        def display(self):
            print("Tên file:", self.file_name)
            print("Dung lượng:", self.file_size,"MB")
            print("Trạng thái:", self.status)
            print("Tiến trình:", self.progress, "%")
            print("Tốc độ:", self.speed, "MB/s")



files = [
    File("baitap.zip", 100),
    File("tailieu.pdf", 20),
    File("hinhanh.jpg", 5),
    File("video.mp4", 200)
]

for file in files:
    file.display()