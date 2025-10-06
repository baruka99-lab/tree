// puzzle71_solver.c
// Адаптация ecloop для Bitcoin Puzzle 71

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pthread.h>
#include <unistd.h>

// Конфигурация для Puzzle 71
#define TARGET_ADDRESS "1PWo3JeB9jrGwfHDNpdGK54CRas7fsVzXU"
#define START_KEY 0x40000000000000000ULL
#define END_KEY 0x7ffffffffffffffffULL
#define MAX_THREADS 245
#define BATCH_SIZE 8192

typedef struct {
    uint64_t start_key;
    uint64_t end_key;
    uint64_t keys_checked;
    uint64_t keys_found;
    pthread_mutex_t lock;
    int thread_id;
} worker_ctx_t;

// Глобальные переменные
volatile int found = 0;
uint64_t global_checked = 0;
uint64_t global_found = 0;
pthread_mutex_t global_lock = PTHREAD_MUTEX_INITIALIZER;

// Функция для конвертации приватного ключа в адрес (упрощенная)
char* private_key_to_address(uint64_t private_key) {
    // Здесь должна быть полная реализация с secp256k1
    // Для примера - заглушка
    static char address[50];
    snprintf(address, sizeof(address), "test_%016llx", private_key);
    return address;
}

// Функция проверки адреса
int check_address(uint64_t private_key) {
    char* address = private_key_to_address(private_key);
    return strcmp(address, TARGET_ADDRESS) == 0;
}

// Рабочая функция для каждого потока
void* worker_thread(void* arg) {
    worker_ctx_t* ctx = (worker_ctx_t*)arg;
    uint64_t current_key = ctx->start_key;
    uint64_t local_checked = 0;
    
    printf("🚀 Поток %d начал: %016llx - %016llx\n", 
           ctx->thread_id, ctx->start_key, ctx->end_key);
    
    while (current_key <= ctx->end_key && !found) {
        // Проверяем пакет ключей
        for (int i = 0; i < BATCH_SIZE && current_key <= ctx->end_key && !found; i++) {
            if (check_address(current_key)) {
                pthread_mutex_lock(&global_lock);
                if (!found) {
                    found = 1;
                    global_found = current_key;
                    printf("\n🎉 НАЙДЕНО! Поток: %d\n", ctx->thread_id);
                    printf("🔑 Приватный ключ: %016llx\n", current_key);
                    
                    // Сохраняем результат
                    FILE* f = fopen("puzzle71_solved.txt", "w");
                    if (f) {
                        fprintf(f, "Puzzle 71 Solved!\n");
                        fprintf(f, "Private Key: %016llx\n", current_key);
                        fprintf(f, "Address: %s\n", TARGET_ADDRESS);
                        fprintf(f, "Found by thread: %d\n", ctx->thread_id);
                        fclose(f);
                    }
                }
                pthread_mutex_unlock(&global_lock);
                break;
            }
            current_key++;
            local_checked++;
        }
        
        // Обновляем статистику каждые 100000 ключей
        if (local_checked % 100000 == 0) {
            pthread_mutex_lock(&global_lock);
            global_checked += local_checked;
            ctx->keys_checked += local_checked;
            local_checked = 0;
            
            // Вывод прогресса
            double progress = ((double)(current_key - ctx->start_key) / 
                             (ctx->end_key - ctx->start_key)) * 100;
            printf("📊 Поток %d: %.2f%% | Всего проверено: %llu\n", 
                   ctx->thread_id, progress, global_checked);
            
            pthread_mutex_unlock(&global_lock);
        }
    }
    
    // Финальное обновление
    pthread_mutex_lock(&global_lock);
    global_checked += local_checked;
    ctx->keys_checked += local_checked;
    printf("✅ Поток %d завершен: %llu ключей\n", ctx->thread_id, ctx->keys_checked);
    pthread_mutex_unlock(&global_lock);
    
    return NULL;
}

// Функция для создания рабочих потоков
void start_search() {
    printf("🔥 ЗАПУСК ПОИСКА PUZZLE 71\n");
    printf("🎯 Адрес: %s\n", TARGET_ADDRESS);
    printf("🔍 Диапазон: %016llx - %016llx\n", START_KEY, END_KEY);
    printf("🔧 Потоков: %d\n", MAX_THREADS);
    printf("📦 Размер пакета: %d\n", BATCH_SIZE);
    printf("⏰ Старт: %s", __TIME__);
    printf("\n" "─" * 50 + "\n");
    
    pthread_t threads[MAX_THREADS];
    worker_ctx_t contexts[MAX_THREADS];
    
    uint64_t total_range = END_KEY - START_KEY + 1;
    uint64_t chunk_size = total_range / MAX_THREADS;
    
    // Создаем потоки
    for (int i = 0; i < MAX_THREADS; i++) {
        contexts[i].thread_id = i;
        contexts[i].start_key = START_KEY + i * chunk_size;
        contexts[i].end_key = (i == MAX_THREADS - 1) ? END_KEY : 
                            contexts[i].start_key + chunk_size - 1;
        contexts[i].keys_checked = 0;
        contexts[i].keys_found = 0;
        pthread_mutex_init(&contexts[i].lock, NULL);
        
        if (pthread_create(&threads[i], NULL, worker_thread, &contexts[i]) != 0) {
            fprintf(stderr, "❌ Ошибка создания потока %d\n", i);
            exit(1);
        }
    }
    
    printf("✅ Все %d потоков созданы\n", MAX_THREADS);
    
    // Ожидаем завершения потоков
    for (int i = 0; i < MAX_THREADS; i++) {
        pthread_join(threads[i], NULL);
        pthread_mutex_destroy(&contexts[i].lock);
    }
    
    // Финальный отчет
    printf("\n" "═" * 50 + "\n");
    if (found) {
        printf("🎉 PUZZLE 71 РЕШЕН!\n");
        printf("🔑 Ключ: %016llx\n", global_found);
        printf("💾 Результат в: puzzle71_solved.txt\n");
    } else {
        printf("❌ Ключ не найден в указанном диапазоне\n");
        printf("📊 Всего проверено: %llu ключей\n", global_checked);
    }
}

int main() {
    start_search();
    return 0;
}
