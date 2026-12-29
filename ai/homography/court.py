import cv2
import numpy as np

WIDTH = 5.18
LENGTH = 13.4
HALF = 6.7


def court(corners, width, height):
    src = np.asarray(corners, dtype=np.float32)
    if (
        src.shape != (4, 2)
        or not np.isfinite(src).all()
        or np.any(src < 0)
        or np.any(src > [width, height])
    ):
        raise ValueError("Invalid corner coordinates")
    if (
        not cv2.isContourConvex(src)
        or cv2.contourArea(src, oriented=True) < width * height * 0.015
        or not (
            src[0, 0] < src[1, 0]
            and src[3, 0] < src[2, 0]
            and max(src[:2, 1]) < min(src[2:, 1])
        )
    ):
        raise ValueError("Use far left, far right, near right, near left")
    return cv2.getPerspectiveTransform(
        src, np.float32([[0, 0], [WIDTH, 0], [WIDTH, LENGTH], [0, LENGTH]])
    )


def project(matrix, points):
    data = np.asarray(points, dtype=float).reshape(-1, 2)
    p = np.column_stack((data, np.ones(len(data)))) @ matrix.T
    return np.divide(
        p[:, :2],
        p[:, 2:],
        where=abs(p[:, 2:]) > 1e-8,
        out=np.full_like(p[:, :2], np.nan),
    )


def zone(xy, side):
    x, y = xy
    if not (-1e-6 <= x <= WIDTH + 1e-6 and -1e-6 <= y <= LENGTH + 1e-6):
        return "ngoài sân"
    if side == "far":
        x, y = WIDTH - x, LENGTH - y
    if y < HALF:
        return "sân đối thủ"
    return (
        ("trái" if x < WIDTH / 2 else "phải")
        + " · "
        + (
            "trước"
            if y < HALF + HALF / 3
            else "giữa"
            if y < HALF + 2 * HALF / 3
            else "sau"
        )
    )
