"""
Clear Redis Cache
Options: all, cache_only, conversations_only
"""
import redis
import sys

# Connect to Redis
client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

def clear_all():
    """Clear everything in Redis"""
    client.flushdb()
    print("✅ All Redis data cleared (FLUSHDB)")

def clear_cache():
    """Clear only query cache"""
    keys = list(client.scan_iter(match="query_cache:*"))
    if keys:
        client.delete(*keys)
        print(f"✅ Cleared {len(keys)} query cache entries")
    else:
        print("ℹ️  No query cache entries found")

def clear_conversations():
    """Clear only conversation history"""
    keys = list(client.scan_iter(match="conversation:*"))
    if keys:
        client.delete(*keys)
        print(f"✅ Cleared {len(keys)} conversation sessions")
    else:
        print("ℹ️  No conversation sessions found")

def show_stats():
    """Show Redis stats"""
    cache_keys = len(list(client.scan_iter(match="query_cache:*")))
    conv_keys = len(list(client.scan_iter(match="conversation:*")))
    total_keys = client.dbsize()
    
    print("\n📊 Redis Statistics:")
    print(f"   Query cache entries: {cache_keys}")
    print(f"   Conversation sessions: {conv_keys}")
    print(f"   Other keys: {total_keys - cache_keys - conv_keys}")
    print(f"   Total keys: {total_keys}")

if __name__ == "__main__":
    print("\n" + "="*60)
    print("🗑️  Redis Cache Cleaner")
    print("="*60 + "\n")
    
    # Show current stats
    show_stats()
    
    # Get command
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
    else:
        print("\nOptions:")
        print("  all            - Clear everything")
        print("  cache          - Clear only query cache")
        print("  conversations  - Clear only conversation history")
        print("  stats          - Show statistics only")
        
        command = input("\nWhat do you want to clear? ").lower()
    
    print()
    
    if command == "all":
        confirm = input("⚠️  Clear ALL Redis data? (yes/no): ")
        if confirm.lower() == "yes":
            clear_all()
        else:
            print("❌ Cancelled")
    
    elif command == "cache":
        clear_cache()
    
    elif command == "conversations":
        clear_conversations()
    
    elif command == "stats":
        pass  # Already shown above
    
    else:
        print(f"❌ Unknown command: {command}")
    
    # Show final stats
    print()
    show_stats()
    print("\n" + "="*60 + "\n")
