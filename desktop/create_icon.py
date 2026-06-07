import struct
import zlib
import os

def create_ico_icon(filename):
    """创建一个多尺寸的 ICO 图标（16x16, 32x32, 48x48, 256x256）"""
    
    def create_png_data(size):
        """创建 PNG 数据"""
        def create_row(y):
            row = [0]  # filter byte
            cx, cy = size / 2, size / 2
            for x in range(size):
                dist = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if dist < size / 2 - 1:
                    row.extend([118, 75, 162, 255])
                else:
                    row.extend([0, 0, 0, 0])
            return bytes(row)
        
        png_signature = b'\x89PNG\r\n\x1a\n'
        ihdr_data = struct.pack('>IIBBBBB', size, size, 8, 6, 0, 0, 0)
        ihdr_crc = zlib.crc32(b'IHDR' + ihdr_data) & 0xffffffff
        ihdr_chunk = struct.pack('>I', 13) + b'IHDR' + ihdr_data + struct.pack('>I', ihdr_crc)
        
        raw_data = b''.join(create_row(y) for y in range(size))
        compressed = zlib.compress(raw_data)
        idat_crc = zlib.crc32(b'IDAT' + compressed) & 0xffffffff
        idat_chunk = struct.pack('>I', len(compressed)) + b'IDAT' + compressed + struct.pack('>I', idat_crc)
        
        iend_crc = zlib.crc32(b'IEND') & 0xffffffff
        iend_chunk = struct.pack('>I', 0) + b'IEND' + struct.pack('>I', iend_crc)
        
        return png_signature + ihdr_chunk + idat_chunk + iend_chunk
    
    sizes = [16, 32, 48, 256]
    png_datas = [create_png_data(s) for s in sizes]
    
    # ICO 文件头
    ico_header = struct.pack('<HHH', 0, 1, len(sizes))
    
    # ICO 目录条目
    entries = []
    offset = 6 + len(sizes) * 16  # header + all entries
    
    for i, size in enumerate(sizes):
        png_size = len(png_datas[i])
        entry = struct.pack('<BBBBHHII',
            0 if size >= 256 else size,  # width (0 = 256)
            0 if size >= 256 else size,  # height
            0,                           # color palette
            0,                           # reserved
            1,                           # color planes
            32,                          # bits per pixel
            png_size,                    # image size
            offset                       # image offset
        )
        entries.append(entry)
        offset += png_size
    
    # 写入 ICO 文件
    with open(filename, 'wb') as f:
        f.write(ico_header)
        for entry in entries:
            f.write(entry)
        for png_data in png_datas:
            f.write(png_data)

output_dir = os.path.dirname(os.path.abspath(__file__))
ico_path = os.path.join(output_dir, 'assets', 'tray-icon.ico')
os.makedirs(os.path.dirname(ico_path), exist_ok=True)
create_ico_icon(ico_path)
print(f'多尺寸 ICO 图标已创建: {ico_path}')
print('包含尺寸: 16x16, 32x32, 48x48, 256x256')
