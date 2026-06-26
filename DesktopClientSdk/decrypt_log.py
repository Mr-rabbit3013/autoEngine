#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
日志解密工具
用于解密使用 EncryptedFileHandler 加密的日志文件

使用方法:
    python decrypt_log.py <加密的日志文件路径> [输出文件路径]

示例:
    python decrypt_log.py /tmp/autoAi/cloud_engine_2025_11_24_runtime.log
    python decrypt_log.py /tmp/autoAi/cloud_engine_2025_11_24_runtime.log decrypted.log
"""
import sys
import os
import base64
import argparse

from nbformat.v4 import output_from_msg


def decrypt_log_file(input_file, output_file=None):
    """
    解密日志文件
    
    :param input_file: 加密的日志文件路径
    :param output_file: 解密后的输出文件路径（如果为 None，则输出到控制台）
    """
    try:
        from cryptography.fernet import Fernet
    except ImportError:
        print("错误: 需要安装 cryptography 库")
        print("请运行: pip install cryptography")
        sys.exit(1)
    
    # 使用与加密时相同的密钥
    encryption_key = base64.urlsafe_b64encode(b'autoai_log_encrypt_key_32bytes!!').decode()
    
    try:
        fernet = Fernet(encryption_key)
    except Exception as e:
        print(f"错误: 无法初始化加密器: {e}")
        sys.exit(1)
    
    if not os.path.exists(input_file):
        print(f"错误: 文件不存在: {input_file}")
        sys.exit(1)
    
    decrypted_lines = []
    encrypted_count = 0
    plain_count = 0
    error_count = 0
    
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.rstrip('\n\r')
                
                # 检查是否是加密的行（以 ENC: 开头）
                if line.startswith('ENC:'):
                    try:
                        # 提取加密的 base64 数据
                        encrypted_b64 = line[4:]  # 跳过 "ENC:" 前缀
                        # 解码 base64
                        encrypted_data = base64.b64decode(encrypted_b64)
                        # 解密
                        decrypted_data = fernet.decrypt(encrypted_data)
                        # 解码为字符串
                        decrypted_text = decrypted_data.decode('utf-8')
                        decrypted_lines.append(decrypted_text)
                        encrypted_count += 1
                    except Exception as e:
                        error_msg = f"[解密错误 第{line_num}行]: {str(e)}"
                        decrypted_lines.append(error_msg)
                        error_count += 1
                        print(f"警告: {error_msg}", file=sys.stderr)
                elif line.startswith('ENCRYPT_ERROR:'):
                    # 这是加密失败时写入的原始消息
                    plain_text = line[14:]  # 跳过 "ENCRYPT_ERROR:" 前缀
                    decrypted_lines.append(plain_text)
                    plain_count += 1
                else:
                    # 普通文本行（可能是未加密的日志）
                    decrypted_lines.append(line)
                    plain_count += 1
        
        # 输出结果
        output_text = '\n'.join(decrypted_lines)
        
        if output_file:
            # 写入文件
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(output_text)
            print(f"✅ 解密完成!")
            print(f"   输入文件: {input_file}")
            print(f"   输出文件: {output_file}")
            print(f"   统计: 加密行={encrypted_count}, 普通行={plain_count}, 错误={error_count}")
        else:
            # 输出到控制台
            print(output_text)
            if encrypted_count > 0 or error_count > 0:
                print(f"\n[统计] 加密行={encrypted_count}, 普通行={plain_count}, 错误={error_count}", 
                      file=sys.stderr)
    
    except Exception as e:
        print(f"错误: 处理文件时出错: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description='解密使用 EncryptedFileHandler 加密的日志文件',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s /tmp/autoAi/cloud_engine_2025_11_24_runtime.log
  %(prog)s /tmp/autoAi/cloud_engine_2025_11_24_runtime.log decrypted.log
  %(prog)s cloud_engine_2025_11_24_runtime.log -o decrypted.log
        """
    )
    #
    # parser.add_argument('input_file', help='加密的日志文件路径')
    # parser.add_argument('-o', '--output', dest='output_file',
    #                    help='解密后的输出文件路径（如果不指定，则输出到控制台）')
    #
    # args = parser.parse_args()

    input_file = 'cloud_engine_2025_12_04_runtime.log'
    output_file = 'decrypted.log'
    
    decrypt_log_file(input_file,output_file)


if __name__ == '__main__':
    main()

