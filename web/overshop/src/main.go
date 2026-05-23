package main

import (
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"log"
	"net/http"
	"os"
	"strconv"
	"strings"
	"sync"
)

type Item struct {
	ID          string `json:"id"`
	Title       string `json:"title"`
	Description string `json:"description"`
	Image       string `json:"image"`
	Price       int    `json:"price"`
	Stock       int    `json:"stock"`
}

type User struct {
	Username  string
	Password  string
	Balance   int
	Inventory map[string]int
}

var (
	mu         sync.Mutex
	nextUserID = 1
	users      = map[string]*User{}
	credentials = map[string]string{}
	sessions   = map[string]string{}
	items      = map[string]Item{
		"soda": {
			ID:          "soda",
			Title:       "Northern Soda",
			Description: "Газированный заряд для ночных смен.",
			Image:       "/static/img/soda.svg",
			Price:       120,
			Stock:       120,
		},
		"chips": {
			ID:          "chips",
			Title:       "Salt & Byte Chips",
			Description: "Солёные чипсы с хрустом компилятора.",
			Image:       "/static/img/chips.svg",
			Price:       170,
			Stock:       80,
		},
		"hoodie": {
			ID:          "hoodie",
			Title:       "overshop hoodie",
			Description: "Мягкий худи для дежурств и релизов.",
			Image:       "/static/img/hoodie.svg",
			Price:       980,
			Stock:       15,
		},
		"backpack": {
			ID:          "backpack",
			Title:       "Night Deploy Pack",
			Description: "Рюкзак с местом для ноутбука и фляги.",
			Image:       "/static/img/backpack.svg",
			Price:       1540,
			Stock:       12,
		},
		"mug": {
			ID:          "mug",
			Title:       "Release Mug",
			Description: "Керамическая кружка для горячих фиксов.",
			Image:       "/static/img/mug.svg",
			Price:       420,
			Stock:       40,
		},
		"stickers": {
			ID:          "stickers",
			Title:       "Sticker Pack",
			Description: "Набор наклеек для ноутбука и каски.",
			Image:       "/static/img/stickers.svg",
			Price:       90,
			Stock:       200,
		},
		"vault_credit": {
			ID:          "vault_credit",
			Title:       "Vault Credit",
			Description: "Enterprise credit package.",
			Image:       "/static/img/vault.svg",
			Price:       50000,
			Stock:       9999,
		},
		"flag": {
			ID:          "flag",
			Title:       "Flag Capsule",
			Description: "Special capsule.",
			Image:       "/static/img/flag.svg",
			Price:       12381273183,
			Stock:       9999,
		},
	}
	flag = readFlag()
)

type registerResp struct {
	UserID  string `json:"user_id"`
	User    string `json:"user"`
	Balance int    `json:"balance"`
}

type buyReq struct {
	ItemID string `json:"item_id"`
	Qty    int    `json:"qty"`
}

type buyResp struct {
	OK         bool   `json:"ok"`
	NewBalance int    `json:"new_balance"`
	Charged    int    `json:"charged"`
	Flag       string `json:"flag,omitempty"`
}

type meResp struct {
	OK      bool   `json:"ok"`
	User    string `json:"user"`
	Balance int    `json:"balance"`
}

type authReq struct {
	Username string `json:"username"`
	Password string `json:"password"`
}

func env(key, fallback string) string {
    if v := os.Getenv(key); v != "" {
        return v
    }
    return fallback
}

func readFlag() string {
    data, err := os.ReadFile("/flag.txt")
    if err != nil {
        return "FLAG is missing call the organizers right now"
    }
    value := strings.TrimSpace(string(data))
    if value == "" {
        return "FLAG is missing call the organizers right now"
    }
    return value
}

func writeJSON(w http.ResponseWriter, code int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(code)
	_ = json.NewEncoder(w).Encode(v)
}

func newSessionID() string {
	buf := make([]byte, 16)
	_, _ = rand.Read(buf)
	return hex.EncodeToString(buf)
}

func setSession(w http.ResponseWriter, username string) string {
	sid := newSessionID()
	sessions[sid] = username
	http.SetCookie(w, &http.Cookie{
		Name:     "overshop_session",
		Value:    sid,
		Path:     "/",
		HttpOnly: true,
		SameSite: http.SameSiteLaxMode,
	})
	return sid
}

func sessionUser(r *http.Request) (string, bool) {
	cookie, err := r.Cookie("overshop_session")
	if err != nil || cookie.Value == "" {
		return "", false
	}
	username, ok := sessions[cookie.Value]
	return username, ok
}

func registerHandler(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		writeJSON(w, http.StatusMethodNotAllowed, map[string]string{"error": "method not allowed"})
		return
	}
	var req authReq
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeJSON(w, http.StatusBadRequest, map[string]string{"error": "bad json"})
		return
	}
	req.Username = strings.TrimSpace(req.Username)
	if req.Username == "" || req.Password == "" {
		writeJSON(w, http.StatusBadRequest, map[string]string{"error": "username and password are required"})
		return
	}
	mu.Lock()
	defer mu.Unlock()
	if _, exists := credentials[req.Username]; exists {
		writeJSON(w, http.StatusConflict, map[string]string{"error": "user already exists"})
		return
	}
	uid := strconv.Itoa(nextUserID)
	nextUserID++
	credentials[req.Username] = req.Password
	users[uid] = &User{
		Username:  req.Username,
		Password:  req.Password,
		Balance:   500,
		Inventory: map[string]int{},
	}
	setSession(w, req.Username)
	writeJSON(w, http.StatusOK, registerResp{UserID: uid, User: req.Username, Balance: users[uid].Balance})
}

func loginHandler(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		writeJSON(w, http.StatusMethodNotAllowed, map[string]string{"error": "method not allowed"})
		return
	}
	var req authReq
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeJSON(w, http.StatusBadRequest, map[string]string{"error": "bad json"})
		return
	}
	req.Username = strings.TrimSpace(req.Username)
	if req.Username == "" || req.Password == "" {
		writeJSON(w, http.StatusBadRequest, map[string]string{"error": "username and password are required"})
		return
	}
	mu.Lock()
	defer mu.Unlock()
	if credentials[req.Username] != req.Password {
		writeJSON(w, http.StatusUnauthorized, map[string]string{"error": "invalid credentials"})
		return
	}
	setSession(w, req.Username)
	writeJSON(w, http.StatusOK, map[string]any{"ok": true, "user": req.Username})
}

func itemsHandler(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		writeJSON(w, http.StatusMethodNotAllowed, map[string]string{"error": "method not allowed"})
		return
	}
	var out []Item
	for _, item := range items {
		out = append(out, item)
	}
	writeJSON(w, http.StatusOK, map[string]any{"items": out})
}

func buyHandler(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		writeJSON(w, http.StatusMethodNotAllowed, map[string]string{"error": "method not allowed"})
		return
	}
	var req buyReq
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeJSON(w, http.StatusBadRequest, map[string]string{"error": "bad json"})
		return
	}
	if req.Qty <= 0 {
		writeJSON(w, http.StatusBadRequest, map[string]string{"error": "qty must be positive"})
		return
	}
	item, ok := items[req.ItemID]
	if !ok {
		writeJSON(w, http.StatusBadRequest, map[string]string{"error": "unknown item"})
		return
	}

	mu.Lock()
	defer mu.Unlock()
	username, ok := sessionUser(r)
	if !ok {
		writeJSON(w, http.StatusUnauthorized, map[string]string{"error": "login required"})
		return
	}
	var user *User
	for _, candidate := range users {
		if candidate.Username == username {
			user = candidate
			break
		}
	}
	if user == nil {
		writeJSON(w, http.StatusUnauthorized, map[string]string{"error": "login required"})
		return
	}

	total := int(int32(item.Price) * int32(req.Qty))
	if user.Balance < total {
		writeJSON(w, http.StatusPaymentRequired, map[string]string{"error": "insufficient funds"})
		return
	}

	user.Balance -= total
	user.Inventory[item.ID] += req.Qty
	items[item.ID] = item
	resp := buyResp{OK: true, NewBalance: user.Balance, Charged: total}
	if item.ID == "flag" && req.Qty > 0 {
		resp.Flag = flag
	}
	writeJSON(w, http.StatusOK, resp)
}

func meHandler(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		writeJSON(w, http.StatusMethodNotAllowed, map[string]string{"error": "method not allowed"})
		return
	}

	mu.Lock()
	defer mu.Unlock()
	username, ok := sessionUser(r)
	if !ok {
		writeJSON(w, http.StatusUnauthorized, map[string]string{"error": "login required"})
		return
	}

	var user *User
	for _, candidate := range users {
		if candidate.Username == username {
			user = candidate
			break
		}
	}
	if user == nil {
		writeJSON(w, http.StatusUnauthorized, map[string]string{"error": "login required"})
		return
	}

	writeJSON(w, http.StatusOK, meResp{OK: true, User: username, Balance: user.Balance})
}

func main() {
	fs := http.FileServer(http.Dir("./static"))
	http.Handle("/static/", http.StripPrefix("/static/", fs))
	http.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/" {
			writeJSON(w, http.StatusNotFound, map[string]string{"error": "not found"})
			return
		}
		http.ServeFile(w, r, "./static/index.html")
	})
	http.HandleFunc("/auth", func(w http.ResponseWriter, r *http.Request) {
		http.ServeFile(w, r, "./static/login.html")
	})
	http.HandleFunc("/shop", func(w http.ResponseWriter, r *http.Request) {
		http.ServeFile(w, r, "./static/shop.html")
	})
	http.HandleFunc("/cart", func(w http.ResponseWriter, r *http.Request) {
		http.ServeFile(w, r, "./static/cart.html")
	})
	http.HandleFunc("/profile", func(w http.ResponseWriter, r *http.Request) {
		http.ServeFile(w, r, "./static/profile.html")
	})
	http.HandleFunc("/register", registerHandler)
	http.HandleFunc("/login", loginHandler)
	http.HandleFunc("/items", itemsHandler)
	http.HandleFunc("/buy", buyHandler)
	http.HandleFunc("/me", meHandler)

	addr := env("ADDR", ":8080")
	fmt.Println("overshop listening on", addr)
	log.Fatal(http.ListenAndServe(addr, nil))
}
