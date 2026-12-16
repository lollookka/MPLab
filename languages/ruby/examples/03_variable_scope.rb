global_var = "I am global"

def show_local
  local_var = "I am local"
  puts local_var
end

puts global_var
show_local
