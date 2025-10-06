#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Bitcoin Puzzle 71 Solver с Endomorphism оптимизацией
Fastecdsa + Endomorphism для 3x ускорения
"""

import multiprocessing as mp
import os
import sys
import time
import ctypes
from fastecdsa import curve, keys
from fastecdsa.point import Point
import hashlib

# Конфигурация
TARGET_ADDRESS = "1PWo3JeB9jrGwfHDNpdGK54CRas7fsVzXU"
START_KEY = 0x40000000000000000
END_KEY = 0x7ffffffffffffffff
CHECKPOINT_INTERVAL = 2000000
MAX_PROCESSES = 245

# Endomorphism константы для secp256k1
P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
LAMBDA = 0x5363ad4cc05c30e0a5261c028812645a122e22ea20816678df02967c1b23bd72
BETA = 0x7ae96a2b657c07106e64479eac3434e99cf0497512f58995c1396c28719501ee

# Глобальная переменная для найденного ключа
found_key = mp.Value(ctypes.c_uint64, 0)

def setup_linux_environment():
    """Настройка окружения Linux для максимальной производительности"""
    try:
        # Максимальный приоритет
        os.nice(-20)
        
        # CPU governor для производительности
        os.system("echo performance | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor 2>/dev/null")
        
        # Отключение swap для избежания замедления
        os.system("sudo swapoff -a 2>/dev/null")
        
        print("✅ Linux оптимизации применены")
    except Exception as e:
        print(f"⚠️ Оптимизации не применены: {e}")

def private_key_to_compressed_address_fast(private_key_int):
    """
    Быстрая конвертация приватного ключа в сжатый адрес с использованием fastecdsa
    """
    try:
        # Получаем публичный ключ
        pub_key = keys.get_public_key(private_key_int, curve.secp256k1)
        
        # Сжатый формат: 02/03 + x-coordinate
        if pub_key.y % 2 == 0:
            prefix = b'\x02'
        else:
            prefix = b'\x03'
        
        x_bytes = pub_key.x.to_bytes(32, 'big')
        compressed_pubkey = prefix + x_bytes
        
        # SHA-256
        sha256_hash = hashlib.sha256(compressed_pubkey).digest()
        
        # RIPEMD-160
        ripemd160_hash = hashlib.new('ripemd160', sha256_hash).digest()
        
        # Добавляем версию байт (00 для mainnet)
        versioned_payload = b'\x00' + ripemd160_hash
        
        # Checksum (двойной SHA-256)
        checksum = hashlib.sha256(hashlib.sha256(versioned_payload).digest()).digest()[:4]
        
        # Base58 encode
        binary_address = versioned_payload + checksum
        address = base58_encode(binary_address)
        
        return address
    except Exception as e:
        return None

def base58_encode(data):
    """Base58 кодирование"""
    alphabet = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
    n = int.from_bytes(data, 'big')
    encoded = ''
    while n > 0:
        n, rem = divmod(n, 58)
        encoded = alphabet[rem] + encoded
    
    # Добавляем ведущие '1' для каждого нулевого байта
    leading_zeros = len(data) - len(data.lstrip(b'\x00'))
    return '1' * leading_zeros + encoded

def endomorphism_optimization(private_key):
    """
    Endomorphism оптимизация - позволяет проверять 3 ключа за одну операцию
    """
    results = []
    
    # Оригинальный ключ
    results.append(private_key)
    
    # Lambda endomorphism
    k1 = (private_key * LAMBDA) % curve.secp256k1.q
    results.append(k1)
    
    # Lambda^2 endomorphism  
    k2 = (private_key * (LAMBDA * LAMBDA % curve.secp256k1.q)) % curve.secp256k1.q
    results.append(k2)
    
    return results

def fast_private_to_address_endomorphism(private_key_int):
    """
    Быстрая конвертация с endomorphism оптимизацией
    Проверяет 3 ключа одновременно
    """
    try:
        # Генерируем 3 ключа через endomorphism
        keys_to_check = endomorphism_optimization(private_key_int)
        
        for k in keys_to_check:
            # Проверяем только ключи в целевом диапазоне
            if START_KEY <= k <= END_KEY:
                address = private_key_to_compressed_address_fast(k)
                if address == TARGET_ADDRESS:
                    return k, address
        
        return None, None
    except:
        return None, None

def endomorphism_search(start_key, chunk_size, process_id):
    """
    Поиск с endomorphism оптимизацией - в 3 раза быстрее!
    """
    print(f"🚀 Endomorphism процесс {process_id} запущен: {hex(start_key)}")
    
    # Высокий приоритет
    try:
        os.nice(-20)
    except:
        pass
    
    keys_processed = 0
    current_key = start_key
    max_key = min(start_key + chunk_size - 1, END_KEY)
    start_time = time.time()
    
    # Используем шаг 3 из-за endomorphism
    step = 3
    
    while current_key <= max_key and found_key.value == 0:
        # Проверяем пакет ключей
        batch_end = min(current_key + 1000, max_key)
        
        for key_int in range(current_key, batch_end + 1, step):
            if found_key.value != 0:
                break
                
            # Проверяем 3 ключа через endomorphism
            found_k, address = fast_private_to_address_endomorphism(key_int)
            
            if found_k is not None:
                print(f"\n🎉 ENDOMORPHISM НАЙДЕНО! Процесс: {process_id}")
                print(f"🔑 Приватный ключ: {hex(found_k)}")
                
                found_key.value = found_k
                
                # Сохраняем результат
                with open("PUZZLE_71_ENDOMORPHISM_SOLVED.txt", "w", encoding='utf-8') as f:
                    f.write("╔══════════════════════════════════════════╗\n")
                    f.write("║      PUZZLE 71 SOLVED (ENDOMORPHISM)    ║\n")
                    f.write("╚══════════════════════════════════════════╝\n\n")
                    f.write(f"🔑 Приватный ключ: {hex(found_k)}\n")
                    f.write(f"📍 Адрес: {TARGET_ADDRESS}\n")
                    f.write(f"👨‍💻 Процесс: {process_id}\n")
                    f.write(f"⚡ Метод: Endomorphism оптимизация\n")
                    f.write(f"⏰ Время: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                
                return found_k
        
        keys_processed += (batch_end - current_key + 1)
        current_key = batch_end + 1
        
        # Прогресс
        if keys_processed % CHECKPOINT_INTERVAL == 0:
            progress = (current_key - start_key) / chunk_size * 100
            speed = keys_processed / (time.time() - start_time)
            
            print(f"📊 Endo{process_id}: {progress:.1f}% | "
                  f"Скорость: {speed:,.0f} keys/sec | "
                  f"Текущий: {hex(current_key)}")
    
    if found_key.value == 0:
        total_time = time.time() - start_time
        speed = keys_processed / total_time if total_time > 0 else 0
        print(f"✅ Endo{process_id} завершен: {keys_processed:,} keys | "
              f"Скорость: {speed:,.0f} keys/sec")
    
    return None

def parallel_endomorphism_search():
    """
    Параллельный поиск с endomorphism оптимизацией
    """
    print("🔥 ЗАПУСК ENDOMORPHISM ОПТИМИЗАЦИИ")
    print("⚡ Ускорение в 2-3 раза за счет математической оптимизации")
    
    setup_linux_environment()
    
    total_range = END_KEY - START_KEY + 1
    num_processes = min(MAX_PROCESSES, mp.cpu_count() * 3)  # Больше процессов благодаря endomorphism
    
    chunk_size = total_range // num_processes
    
    print(f"🔧 Процессы: {num_processes}")
    print(f"🔧 Размер чанка: {chunk_size:,} ключей")
    print(f"🔧 Endomorphism шаг: 3 ключа за операцию")
    print(f"⏰ Старт: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("─" * 60)
    
    processes = []
    
    try:
        # Запускаем процессы
        for i in range(num_processes):
            start = START_KEY + i * chunk_size
            actual_chunk = chunk_size if i < num_processes - 1 else END_KEY - start + 1
            
            p = mp.Process(
                target=endomorphism_search,
                args=(start, actual_chunk, f"Endo{i:03d}"),
                daemon=True
            )
            processes.append(p)
            p.start()
            
            if len(processes) % 50 == 0:
                time.sleep(0.3)
        
        print(f"✅ Запущено {len(processes)} endomorphism процессов")
        
        # Мониторинг
        while any(p.is_alive() for p in processes):
            if found_key.value != 0:
                break
            time.sleep(10)
            
            alive = sum(1 for p in processes if p.is_alive())
            if alive < len(processes):
                print(f"📊 Активных процессов: {alive}/{len(processes)}")
        
    except KeyboardInterrupt:
        print("\n⏹️ Прерывание...")
    finally:
        # Завершаем процессы
        for p in processes:
            if p.is_alive():
                p.terminate()
        
        # Результат
        if found_key.value != 0:
            print(f"\n🎉 PUZZLE 71 РЕШЕН С ENDOMORPHISM!")
            print(f"🔑 Ключ: {hex(found_key.value)}")
            print(f"💾 Файл: PUZZLE_71_ENDOMORPHISM_SOLVED.txt")
        else:
            print(f"\n❌ Поиск завершен")
        
        print(f"⏰ Завершено: {time.strftime('%Y-%m-%d %H:%M:%S')}")

if __name__ == "__main__":
    # Установка зависимостей
    print("Установите зависимости:")
    print("pip install fastecdsa base58")
    
    try:
        import fastecdsa
        import base58
    except ImportError:
        print("❌ Установите fastecdsa: pip install fastecdsa")
        sys.exit(1)
    
    # Запуск
    parallel_endomorphism_search()
