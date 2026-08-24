---
name: botanical-organic-designer
description: >
  Skill cốt lõi về thiết kế UI/UX theo phong cách Botanical / Organic Serif cho project TTTN
  (Hệ thống điểm danh & kiểm soát ra vào bằng nhận diện khuôn mặt).
  Dùng skill này bất cứ khi nào bạn cần:
    - Redesign bất kỳ trang/component nào sang phong cách Botanical
    - Tạo component mới phải nhất quán với design system này
    - Xây dựng mobile app (React Native) cùng ngôn ngữ thiết kế
    - Thêm token màu, typography, spacing vào Ant Design ConfigProvider
---

# Botanical / Organic Serif — Design Skill

> **Project context:** React 19 + TypeScript + Vite + **Ant Design v6** + Zustand + React Router v7.
> Stack **không dùng Tailwind**. Mọi style viết bằng CSS-in-JS inline object hoặc CSS Modules.
> Tham chiếu file chính: `frontend/src/index.css`, `frontend/src/App.tsx`, `frontend/src/layouts/AppLayout.tsx`.

---

## 1. Triết lý thiết kế

Phong cách **Botanical / Organic Serif** là một "digital ode to nature" — ấm áp, tinh tế, và có chủ đích.
Nó từ chối sự sắc bén siêu-kỹ-thuật số của tech aesthetics hiện đại để ưu tiên:

| Giá trị cốt lõi | Biểu hiện thực tế |
|---|---|
| **Organic Softness** | Góc bo tròn nhiều, hình chảy như đá mài hoặc lá cuộn |
| **Typographic Elegance** | Playfair Display (serif) + Source Sans 3 (sans), scale lớn |
| **Earthbound Palette** | Màu từ thiên nhiên — rừng, đất sét, cây xô thơm, gạch |
| **Tactile Texture** | SVG fractal noise overlay trên nền — bắt buộc |
| **Breathing Space** | Whitespace rộng rãi, không chen chúc |
| **Graceful Motion** | Animation chậm, mượt — như cây đung đưa trong gió |

---

## 2. Design Token System

### 2.1 Bảng màu (CSS Custom Properties)

```css
/* Dán vào :root trong frontend/src/index.css */
:root {
  /* === Nền & Bề mặt === */
  --color-bg:           #F9F8F4; /* Warm Alabaster / Rice Paper */
  --color-surface:      #FFFFFF; /* Card surface */
  --color-surface-alt:  #F2F0EB; /* Card alt / input fill */

  /* === Text === */
  --color-fg:           #2D3A31; /* Deep Forest Green — text chính */
  --color-fg-muted:     #6B7A6E; /* Text phụ */
  --color-fg-on-dark:   #FFFFFF; /* Text trên nền tối */

  /* === Brand === */
  --color-primary:      #2D3A31; /* Deep Forest Green — button primary */
  --color-sage:         #8C9A84; /* Sage Green — accent, icon, link */
  --color-clay:         #DCCFC2; /* Soft Clay — secondary bg, badge */
  --color-terracotta:   #C27B66; /* Terracotta — CTA hover, alert warm */

  /* === Đường viền === */
  --color-border:       #E6E2DA; /* Stone — border mỏng, tinh tế */

  /* === Shadow (diffused, không harsh) === */
  --shadow-sm:  0 4px  6px  -1px rgba(45,58,49,0.05);
  --shadow-md:  0 10px 15px -3px rgba(45,58,49,0.05);
  --shadow-lg:  0 20px 40px -10px rgba(45,58,49,0.05);
  --shadow-xl:  0 25px 50px -12px rgba(45,58,49,0.15);

  /* === Spacing scale === */
  --space-1:  4px;
  --space-2:  8px;
  --space-3:  12px;
  --space-4:  16px;
  --space-6:  24px;
  --space-8:  32px;
  --space-12: 48px;
  --space-16: 64px;
  --space-24: 96px;
  --space-32: 128px;

  /* === Border Radius === */
  --radius-sm:   8px;
  --radius-md:   16px;
  --radius-lg:   24px;  /* = rounded-3xl */
  --radius-xl:   40px;
  --radius-full: 9999px; /* pill */

  /* === Transition === */
  --transition-fast:   150ms ease-out;
  --transition-normal: 300ms ease-out;
  --transition-slow:   500ms ease-out;
  --transition-drama:  700ms ease-out;
}
```

### 2.2 Typography

```css
/* Import Google Fonts — thêm vào <head> của index.html */
/* <link rel="preconnect" href="https://fonts.googleapis.com"> */
/* <link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,600;0,700;1,600;1,700&family=Source+Sans+3:wght@400;500&display=swap" rel="stylesheet"> */

:root {
  --font-heading: 'Playfair Display', Georgia, serif;
  --font-body:    'Source Sans 3', system-ui, sans-serif;
}

body {
  font-family: var(--font-body);
  background-color: var(--color-bg);
  color: var(--color-fg);
}

/* Heading styles */
h1, h2, h3 { font-family: var(--font-heading); font-weight: 700; }

/* Scale */
/* text-5xl → 3rem | text-6xl → 3.75rem | text-7xl → 4.5rem */
```

---

## 3. Ant Design ConfigProvider — ánh xạ token

Đây là cách bridge design tokens vào Ant Design v6. Đặt trong `App.tsx`:

```tsx
// frontend/src/App.tsx
import { ConfigProvider } from 'antd';

const botanicalTheme = {
  token: {
    // === Brand Colors ===
    colorPrimary:        '#2D3A31', // Deep Forest Green
    colorLink:           '#8C9A84', // Sage
    colorSuccess:        '#8C9A84',
    colorWarning:        '#C27B66', // Terracotta
    colorError:          '#c0392b',
    colorInfo:           '#8C9A84',

    // === Text ===
    colorText:           '#2D3A31',
    colorTextSecondary:  '#6B7A6E',
    colorTextTertiary:   '#9aaa9d',

    // === Surface ===
    colorBgBase:         '#F9F8F4',
    colorBgContainer:    '#FFFFFF',
    colorBgLayout:       '#F9F8F4',
    colorBgElevated:     '#FFFFFF',
    colorBgSpotlight:    '#F2F0EB',

    // === Border ===
    colorBorder:         '#E6E2DA',
    colorBorderSecondary:'#EDE9E2',

    // === Radius ===
    borderRadius:         8,   // input, tag nhỏ
    borderRadiusLG:      16,   // card, modal
    borderRadiusXS:       4,

    // === Typography ===
    fontFamily:          "'Source Sans 3', system-ui, sans-serif",
    fontSize:            15,
    fontSizeLG:          16,
    fontSizeXL:          18,
    fontSizeHeading1:    36,
    fontSizeHeading2:    28,
    fontSizeHeading3:    22,
    fontWeightStrong:    600,

    // === Spacing ===
    padding:             16,
    paddingLG:           24,
    paddingXL:           32,
    marginLG:            24,

    // === Shadow ===
    boxShadow:           '0 4px 6px -1px rgba(45,58,49,0.05)',
    boxShadowSecondary:  '0 10px 15px -3px rgba(45,58,49,0.05)',

    // === Motion ===
    motionDurationSlow:  '0.5s',
    motionDurationMid:   '0.3s',
    motionDurationFast:  '0.15s',
    motionEaseOut:       'cubic-bezier(0.12, 0, 0.39, 0)',
  },
  components: {
    // Layout sidebar
    Layout: {
      siderBg:           '#2D3A31',
      headerBg:          '#F9F8F4',
      triggerBg:         '#3d4e41',
    },
    // Menu trong sidebar
    Menu: {
      darkItemBg:        '#2D3A31',
      darkItemColor:     '#c8d4c9',
      darkItemHoverBg:   '#3d4e41',
      darkItemSelectedBg:'#8C9A84',
      darkItemSelectedColor: '#FFFFFF',
      itemBorderRadius:  8,
    },
    // Button
    Button: {
      borderRadius:      9999,  // pill
      primaryColor:      '#FFFFFF',
      defaultBg:         'transparent',
      defaultBorderColor:'#8C9A84',
      defaultColor:      '#8C9A84',
      fontWeight:        500,
    },
    // Card
    Card: {
      borderRadius:      24,
      boxShadow:         '0 4px 6px -1px rgba(45,58,49,0.05)',
      headerBg:          'transparent',
    },
    // Input
    Input: {
      borderRadius:      8,
      activeBorderColor: '#8C9A84',
      hoverBorderColor:  '#8C9A84',
      activeShadow:      '0 0 0 2px rgba(140,154,132,0.15)',
    },
    // Select
    Select: {
      borderRadius:      8,
    },
    // Table
    Table: {
      headerBg:          '#F2F0EB',
      rowHoverBg:        '#F9F8F4',
      borderColor:       '#E6E2DA',
    },
    // Tag
    Tag: {
      borderRadius:      9999,
      defaultBg:         '#F2F0EB',
      defaultColor:      '#6B7A6E',
    },
  },
};

// Dùng trong JSX:
// <ConfigProvider theme={botanicalTheme} locale={viVN}>
```

---

## 4. Paper Grain Texture — BẮT BUỘC

Texture này là "linh hồn" của design — biến nền digital phẳng thành bề mặt giấy ấm áp.
Thêm vào **root layout** (AppLayout.tsx và LoginPage.tsx):

```tsx
// Component tái sử dụng: frontend/src/components/PaperGrain.tsx
export function PaperGrain() {
  return (
    <div
      aria-hidden="true"
      style={{
        pointerEvents: 'none',
        position:      'fixed',
        inset:         0,
        zIndex:        9999,
        opacity:       0.018,
        backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 400 400' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noiseFilter'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noiseFilter)'/%3E%3C/svg%3E")`,
        backgroundRepeat: 'repeat',
      }}
    />
  );
}
```

---

## 5. Component Patterns

### 5.1 Button Styles

```tsx
// Primary — Forest Green Pill
<Button
  type="primary"
  style={{
    borderRadius:    9999,
    fontWeight:      500,
    letterSpacing:   '0.05em',
    textTransform:   'uppercase',
    fontSize:        13,
    height:          44,
    paddingInline:   24,
    transition:      'all 0.3s ease-out',
  }}
>
  Bắt đầu giám sát
</Button>

// Secondary — Sage outline pill
<Button
  style={{
    borderRadius:    9999,
    borderColor:     '#8C9A84',
    color:           '#8C9A84',
    fontWeight:      500,
    height:          44,
  }}
>
  Huỷ
</Button>
```

### 5.2 Card — Botanical

```tsx
<Card
  style={{
    borderRadius:    24,
    border:          '1px solid #E6E2DA',
    boxShadow:       '0 4px 6px -1px rgba(45,58,49,0.05)',
    background:      '#FFFFFF',
    transition:      'box-shadow 0.5s ease-out, transform 0.5s ease-out',
  }}
  // Hover effect dùng onMouseEnter/onMouseLeave hoặc CSS class
  bodyStyle={{ padding: 24 }}
/>
```

### 5.3 Status Tag

```tsx
// Thay thế Tag màu sắc mặc định của Ant Design
const statusStyles: Record<string, React.CSSProperties> = {
  success: { background: '#edf2ec', color: '#2D3A31', border: '1px solid #8C9A84' },
  warning: { background: '#f9f0ea', color: '#8a4d35', border: '1px solid #C27B66' },
  error:   { background: '#fdf0ef', color: '#a33228', border: '1px solid #e05c5c' },
  default: { background: '#F2F0EB', color: '#6B7A6E', border: '1px solid #E6E2DA' },
};

<Tag style={{ borderRadius: 9999, ...statusStyles[tone] }}>{label}</Tag>
```

### 5.4 Page Section Heading

```tsx
// Dùng cho title của mỗi trang / section
<h2 style={{
  fontFamily:    "'Playfair Display', Georgia, serif",
  fontSize:      28,
  fontWeight:    700,
  color:         '#2D3A31',
  marginBottom:  4,
}}>
  Giám sát <em style={{ fontStyle: 'italic', color: '#8C9A84' }}>realtime</em>
</h2>
```

### 5.5 Data Table — Botanical

```tsx
// Áp dụng cho AccessLogsPage, UnknownLogsPage, UsersPage
<Table
  style={{
    borderRadius:  24,
    overflow:      'hidden',
    border:        '1px solid #E6E2DA',
  }}
  // Kết hợp với botanicalTheme trong ConfigProvider
/>
```

### 5.6 Sidebar — Dark Forest

Sidebar màu Deep Forest Green `#2D3A31`:
- Logo/Brand: chữ italic Playfair, màu `#c8d4c9`  
- Menu items: `color: #c8d4c9`, hover: bg `#3d4e41`  
- Selected: bg `#8C9A84`, text trắng  
- Divider: `rgba(255,255,255,0.08)`

### 5.7 Feed / Activity List

```tsx
// Realtime event feed (DashboardPage)
<div style={{
  borderRadius:  16,
  background:    '#F2F0EB',
  padding:       '12px 16px',
  marginBottom:  8,
  display:       'flex',
  gap:           12,
  alignItems:    'flex-start',
  transition:    'background 0.3s ease-out',
}}>
  <span style={{ color: '#9aaa9d', fontSize: 12, minWidth: 60, fontVariantNumeric: 'tabular-nums' }}>
    {time}
  </span>
  <span style={{ color: toneColor, flex: 1 }}>{text}</span>
</div>
```

---

## 6. Arch Image Effect (cho camera preview)

```css
/* Tạo viền arch phong cách botanical cho camera video */
.camera-arch {
  border-radius: 200px 200px 24px 24px; /* Roman arch */
  overflow: hidden;
  border: 1px solid #E6E2DA;
  box-shadow: 0 20px 40px -10px rgba(45,58,49,0.05);
}
```

```tsx
<div className="camera-arch" style={{ maxWidth: 640, margin: '0 auto' }}>
  <video ref={videoRef} ... />
  <canvas ref={canvasRef} ... />
</div>
```

---

## 7. Animation & Micro-interactions

### Hover card lift
```tsx
// State-driven hover cho card
const [hovered, setHovered] = useState(false);

<div
  onMouseEnter={() => setHovered(true)}
  onMouseLeave={() => setHovered(false)}
  style={{
    transform:  hovered ? 'translateY(-4px)' : 'translateY(0)',
    boxShadow:  hovered
      ? '0 20px 40px -10px rgba(45,58,49,0.12)'
      : '0 4px 6px -1px rgba(45,58,49,0.05)',
    transition: 'transform 0.5s ease-out, box-shadow 0.5s ease-out',
  }}
>
```

### Fade-in on mount (scroll reveal)
```tsx
// Simple fade-up animation
const [visible, setVisible] = useState(false);
useEffect(() => { const t = setTimeout(() => setVisible(true), 50); return () => clearTimeout(t); }, []);

style={{
  opacity:    visible ? 1 : 0,
  transform:  visible ? 'translateY(0)' : 'translateY(16px)',
  transition: 'opacity 0.6s ease-out, transform 0.6s ease-out',
}}
```

### Staggered list items
```tsx
items.map((item, i) => (
  <div
    key={item.key}
    style={{
      opacity:          visible ? 1 : 0,
      transform:        visible ? 'translateY(0)' : 'translateY(12px)',
      transition:       `opacity 0.5s ease-out ${i * 80}ms, transform 0.5s ease-out ${i * 80}ms`,
    }}
  />
))
```

---

## 8. Layout & Spacing Guidelines

| Vị trí | Giá trị |
|---|---|
| Page padding (desktop) | `24px 32px` |
| Page padding (mobile) | `16px` |
| Section gap | `24px` (gutter), `32px` giữa các card row |
| Card inner padding | `24px` |
| Card gap trong grid | `24px` |
| Header height | `64px` |
| Sidebar width | `240px` (collapsed: `0` trên mobile) |

### Grid pattern
```tsx
<div style={{
  display:             'grid',
  gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
  gap:                 24,
}}>
```

---

## 9. Responsive Strategy

| Breakpoint | Ant Design | Pixel |
|---|---|---|
| xs (mobile) | `xs` | < 576px |
| sm (phablet) | `sm` | ≥ 576px |
| md (tablet) | `md` | ≥ 768px |
| lg (desktop) | `lg` | ≥ 992px |
| xl (wide) | `xl` | ≥ 1200px |

**Rules:**
- Sidebar: `breakpoint="lg" collapsedWidth="0"` (đã có sẵn trong AppLayout)
- Camera preview: `maxWidth: '100%'`, arch radius giảm trên mobile
- Card grid: `repeat(auto-fit, minmax(280px, 1fr))` — tự co giãn
- Typography: heading `clamp(20px, 4vw, 36px)`
- Touch targets: tối thiểu `44px` chiều cao

---

## 10. Icon Usage (Ant Design Icons)

```tsx
// Dùng icon nhẹ, stroke style — không đặt trong box nặng
// Đặt trong soft circle nếu cần highlight
<div style={{
  width:        40,
  height:       40,
  borderRadius: '50%',
  background:   '#F2F0EB',
  display:      'flex',
  alignItems:   'center',
  justifyContent: 'center',
  color:        '#8C9A84',
}}>
  <CameraOutlined style={{ fontSize: 18 }} />
</div>
```

---

## 11. Mobile App (React Native) — Design Tokens

Khi xây dựng React Native app với cùng design language:

```ts
// design-system/tokens.ts (dùng chung React Native)
export const colors = {
  bg:          '#F9F8F4',
  surface:     '#FFFFFF',
  surfaceAlt:  '#F2F0EB',
  fg:          '#2D3A31',
  fgMuted:     '#6B7A6E',
  primary:     '#2D3A31',
  sage:        '#8C9A84',
  clay:        '#DCCFC2',
  terracotta:  '#C27B66',
  border:      '#E6E2DA',
} as const;

export const spacing = {
  xs:  4,
  sm:  8,
  md:  16,
  lg:  24,
  xl:  32,
  xxl: 48,
} as const;

export const radius = {
  sm:   8,
  md:   16,
  lg:   24,
  pill: 999,
} as const;

export const typography = {
  // React Native dùng font name khác
  heading: 'PlayfairDisplay-Bold',    // cần link font
  body:    'SourceSans3-Regular',
  sizes: {
    xs:   12,
    sm:   14,
    md:   16,
    lg:   18,
    xl:   22,
    h3:   22,
    h2:   28,
    h1:   36,
  },
} as const;

export const shadows = {
  sm: {
    shadowColor:   '#2D3A31',
    shadowOffset:  { width: 0, height: 2 },
    shadowOpacity: 0.05,
    shadowRadius:  4,
    elevation:     2,
  },
  md: {
    shadowColor:   '#2D3A31',
    shadowOffset:  { width: 0, height: 4 },
    shadowOpacity: 0.06,
    shadowRadius:  12,
    elevation:     4,
  },
} as const;
```

### React Native Component Patterns

```tsx
// Button Primary (RN)
<TouchableOpacity
  style={{
    backgroundColor: colors.primary,
    borderRadius:    radius.pill,
    paddingVertical: 12,
    paddingHorizontal: 24,
    alignItems:      'center',
    minHeight:       48,
  }}
  activeOpacity={0.85}
>
  <Text style={{ color: '#fff', fontFamily: typography.body, fontWeight: '600', letterSpacing: 0.8, textTransform: 'uppercase', fontSize: 13 }}>
    {label}
  </Text>
</TouchableOpacity>

// Card (RN)
<View style={{
  backgroundColor: colors.surface,
  borderRadius:    radius.lg,
  padding:         spacing.lg,
  borderWidth:     1,
  borderColor:     colors.border,
  ...shadows.sm,
}}>
```

---

## 12. Checklist khi redesign 1 trang

Trước khi bắt đầu code, kiểm tra:

- [ ] `ConfigProvider` đã có `botanicalTheme`?
- [ ] Google Fonts (Playfair Display + Source Sans 3) đã import trong `index.html`?
- [ ] `PaperGrain` component đã được mount trong layout?
- [ ] CSS variables đã khai báo trong `:root` của `index.css`?
- [ ] Sidebar dùng màu `#2D3A31`?
- [ ] Tất cả button là pill-shaped (`border-radius: 9999px`)?
- [ ] Card dùng `border-radius: 24px` + `border: 1px solid #E6E2DA`?
- [ ] Không dùng màu xanh dương mặc định của Ant Design?
- [ ] Hover states có transition `0.3s–0.5s ease-out`?
- [ ] Touch targets ≥ 44px?
- [ ] Responsive breakpoint `lg` cho sidebar?

---

## 13. File Structure Tham Chiếu

```
frontend/src/
├── index.css                    ← CSS variables + body typography
├── App.tsx                      ← ConfigProvider với botanicalTheme
├── components/
│   ├── PaperGrain.tsx           ← Texture overlay (mount 1 lần)
│   └── charts/                  ← Chart components
├── layouts/
│   └── AppLayout.tsx            ← Sidebar + Header layout
├── pages/
│   ├── LoginPage.tsx
│   ├── DashboardPage.tsx
│   ├── UsersPage.tsx
│   ├── AccessLogsPage.tsx
│   ├── UnknownLogsPage.tsx
│   ├── CamerasPage.tsx
│   ├── EvaluationsPage.tsx
│   └── SettingsPage.tsx
└── store/
    └── authStore.ts

docs/design-system/
└── SKILL.md                     ← (file này)
```

---

## 14. Quick Reference — Color Cheat Sheet

```
Background  : #F9F8F4  ████  Warm Alabaster
Surface     : #FFFFFF  ████  White
Surface Alt : #F2F0EB  ████  Light Clay
Text Main   : #2D3A31  ████  Deep Forest Green
Text Muted  : #6B7A6E  ████  Sage Muted
Sage        : #8C9A84  ████  Sage Green (accent)
Clay        : #DCCFC2  ████  Soft Clay (secondary)
Terracotta  : #C27B66  ████  Terracotta (CTA hover)
Border      : #E6E2DA  ████  Stone
```
