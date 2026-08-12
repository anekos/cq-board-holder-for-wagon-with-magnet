"""金属ワゴンの側面にマグネットで固定する、薄板収納ホルダー。

座標系 (mm):

    X … ワゴン側面に沿った横方向 (0 .. plate_width)
    Y … ワゴン面から離れる方向 (ワゴン面 = Y0)
    Z … 鉛直方向 (0 .. plate_height)

ワゴン面 (Y=0) 〜 wall_height までが「下の壁」と「奥の壁」、
その先の plate_thickness 分がワゴンと平行な広い板。
ボードは ワゴン面 と 広い板 の間 (幅 wall_height) に差し込む。
マグネットは ワゴンに接する 下 / 奥 の壁の端面 (Y=0) に埋め込む。
"""

import cadquery as cq
from click_cadquery.git import version_number as ver
from pydantic import BaseModel


class Param(BaseModel):
    # ワゴンと平行な広い板
    plate_width: float = 200.0
    plate_height: float = 200.0
    plate_thickness: float = 5.0

    # ワゴンに垂直な壁 (下 / 奥) の張り出し = ボードの収納幅
    wall_height: float = 40.0

    # 広い板の 手前上 (X 最大 / Z 最大) の角を斜めに落とす量。0 で無効。
    corner_cut_x: float = 120.0
    corner_cut_z: float = 120.0

    # マグネット
    magnet_diameter: float = 15.0
    magnet_thickness: float = 3.0
    magnet_margin: float = 4.0  # 壁の厚み = マグネット直径 + このマージン
    magnet_clearance: float = 0.3  # 穴径の嵌合クリアランス
    magnet_count: int = 3  # 下の壁 / 奥の壁 それぞれの個数

    fillet: float = 2.0

    @property
    def wall_thickness(self) -> float:
        """ワゴンに垂直な壁の厚み。マグネットを収める幅を確保する。"""
        return self.magnet_diameter + self.magnet_margin

    @property
    def filename(self) -> str:
        return (
            f"v{ver()}-{self.plate_width:g}x{self.plate_height:g}"
            f"-w{self.wall_height:g}-t{self.plate_thickness:g}"
            f"-m{self.magnet_count}.stl"
        )


def _magnet_pockets(param: Param) -> cq.Workplane:
    """ワゴンに接する端面 (Y=0) から掘るマグネット穴の切削体。"""
    radius = (param.magnet_diameter + param.magnet_clearance) / 2
    over = 0.1  # 端面と同一平面になるのを避けるための食い込み
    height = param.magnet_thickness + over
    center = param.wall_thickness / 2  # 壁の厚み方向の中心
    axis = cq.Vector(0, 1, 0)

    solids: list[cq.Shape] = []
    for i in range(param.magnet_count):
        ratio = (i + 0.5) / param.magnet_count
        # 下の壁: X 方向に等間隔、壁厚の中心 (Z = center)
        solids.append(
            cq.Solid.makeCylinder(
                radius,
                height,
                cq.Vector(param.plate_width * ratio, -over, center),
                axis,
            )
        )
        # 奥の壁: Z 方向に等間隔、壁厚の中心 (X = center)
        solids.append(
            cq.Solid.makeCylinder(
                radius,
                height,
                cq.Vector(center, -over, param.plate_height * ratio),
                axis,
            )
        )

    return cq.Workplane("XY").newObject(solids)


def _corner_cut(param: Param) -> cq.Workplane:
    """広い板の 手前上 の角を斜めに落とす切削体。

    板の厚み方向 (Y) だけを貫くので、下 / 奥 の壁は削らない。
    "XZ" 平面はローカル (u, v) が (X, Z) に対応し、法線が -Y なので
    extrude に負値を渡すと +Y 方向へ伸びる。
    """
    over = 0.1
    x0 = param.plate_width - param.corner_cut_x
    z0 = param.plate_height - param.corner_cut_z
    x1 = param.plate_width + over
    z1 = param.plate_height + over

    return (
        cq.Workplane("XZ")
        .polyline([(x0, z1), (x1, z0), (x1, z1)])
        .close()
        .extrude(-(param.plate_thickness + 2 * over))
        .translate((0, param.wall_height - over, 0))
    )


def build(param: Param) -> cq.Workplane:
    wt = param.wall_thickness
    wh = param.wall_height

    # ワゴンと平行な広い板
    plate = (
        cq.Workplane("XY")
        .box(
            param.plate_width, param.plate_thickness, param.plate_height, centered=False
        )
        .translate((0, wh, 0))
    )
    # 下の壁 (ボードを支える)
    bottom = cq.Workplane("XY").box(param.plate_width, wh, wt, centered=False)
    # 奥の壁 (ボードが横に抜けるのを止める)
    back = cq.Workplane("XY").box(wt, wh, param.plate_height, centered=False)

    result = plate.union(bottom).union(back)

    # 角落としはフィレットより先に。新しくできる稜も一緒に丸める。
    if param.corner_cut_x > 0 and param.corner_cut_z > 0:
        result = result.cut(_corner_cut(param))

    if param.fillet > 0:
        result = result.edges("|Y").fillet(param.fillet)

    return result.cut(_magnet_pockets(param))
