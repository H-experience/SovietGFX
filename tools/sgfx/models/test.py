import kit


def build(h=10.0):
    kit.box(0, 0, 0, 16, 16, 0.05, kit.mat("#7c8c6c"))
    kit.box(0, 0, 0, 4, 4, h, kit.mat("#c8c8c8"))
    kit.box(12, 12, 0, 16, 16, 2, kit.mat("#a03030"))
