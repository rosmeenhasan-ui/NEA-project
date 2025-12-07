# External Sources Used in Cookbook Application

This document lists all external sources, tutorials, and references used in the development of this project.

---

## 1. W3Schools - Filter List Tutorial

**URL**: https://www.w3schools.com/howto/howto_js_filter_lists.asp

**Location Used**: `templates/discover.html`

**Purpose**: Search filter functionality for recipes

**What Was Used**: 
- JavaScript pattern for filtering/searching list items
- Real-time search functionality with `onkeyup` event
- Case-insensitive search using `toUpperCase()` and `indexOf()`
- Show/hide pattern for filtering elements

**Adaptation**: Adapted from filtering a simple list to filtering recipe cards in a grid layout, searching across recipe name, type, and author.

---

## 2. W3Schools - Filter Dropdown Tutorial

**URL**: https://www.w3schools.com/howto/howto_js_filter_dropdown.asp

**Location Used**: `templates/discover.html` and `static/styles-discover.css`

**Purpose**: Dropdown menu with searchable filter options for recipe types

**What Was Used**: 
- Dropdown HTML structure with button and content div
- JavaScript functions:
  - `toggleDropdown()` - Opens/closes dropdown
  - `filterDropdown()` - Filters dropdown options as user types
  - Click outside to close functionality
- CSS styling pattern for dropdown appearance
- Search input within dropdown menu

**Adaptation**: Adapted dropdown styling to match website's green color scheme (#2C6E49), integrated with existing search filter to work simultaneously, and customized for recipe type filtering (Starter, Main, Sides, Dessert).

---

## 3. GeeksforGeeks - Canvas Image Cropping

**URL**: https://www.geeksforgeeks.org/html/how-to-crop-an-image-using-canvas/

**Location Used**: `static/cropper.js`

**Purpose**: Canvas-based image cropping implementation

**What Was Used**: 
- Canvas API methods for image manipulation
- `drawImage()` method for rendering images on canvas
- `getImageData()` and canvas manipulation techniques
- Cropping logic using canvas coordinates

**Adaptation**: Integrated into custom `ImageCropper` class, removed mousewheel zoom functionality as requested, simplified to drag-only interaction, and customized for recipe image upload workflow.

---

## 4. MDN (Mozilla Developer Network) - Canvas API Documentation

**URL**: https://developer.mozilla.org/en-US/docs/Web/API/Canvas_API

**Location Used**: `static/cropper.js`

**Purpose**: Canvas manipulation for image cropping

**What Was Used**: 
- Canvas API reference for `drawImage()` method
- Canvas context methods and properties
- Best practices for canvas image manipulation
- Understanding of canvas coordinate systems

**Adaptation**: Used as reference documentation to implement canvas-based cropping functionality in combination with GeeksforGeeks tutorial.

---

## 5. Unsplash API

**URL**: https://unsplash.com/developers
**API Documentation**: https://unsplash.com/documentation

**Location Used**: `app.py` (image search endpoint)

**Purpose**: Image search functionality for recipe uploads

**What Was Used**: 
- Unsplash API integration for searching food images
- REST API endpoint for image search
- Image URL retrieval and display

**Note**: This is an API service integration, not copied code. The integration follows Unsplash API documentation and terms of service, including proper attribution requirements.

---

## Summary

**Total External Sources**: 5
- 2 Tutorials from W3Schools (search filter + dropdown filter)
- 1 Tutorial from GeeksforGeeks (canvas cropping)
- 1 Reference from MDN (canvas API documentation)
- 1 API Service (Unsplash - integration, not code sourcing)

**Important Notes**:
- All code has been adapted and customized to fit the application's structure and styling
- Implementations follow tutorial patterns but are tailored for the recipe application
- No code was directly copied; all implementations were adapted and integrated into the project
- All external code patterns have been modified to match the project's coding style and design theme

---

## 6. W3Schools - Modal Boxes Tutorial

**URL**: https://www.w3schools.com/howto/howto_css_modals.asp

**Location Used**: `templates/forum.html` and `static/styles-forum.css`

**Purpose**: Modal popup for creating new forum posts

**What Was Used**: 
- Modal HTML structure with overlay background
- JavaScript to show/hide modal with `display: block/none`
- Close button with `&times;` character
- Click outside to close functionality
- CSS styling for modal overlay and content container

**Adaptation**: Adapted modal styling to match website's green color scheme, integrated with form for post creation, and customized for forum post submission workflow.

---

## 7. W3Schools - Cards Tutorial

**URL**: https://www.w3schools.com/howto/howto_css_cards.asp

**Location Used**: `templates/forum.html` and `static/styles-forum.css`

**Purpose**: Card-based layout for displaying forum posts

**What Was Used**: 
- Card HTML structure with header, body, and footer sections
- CSS box-shadow for card elevation
- Hover effects for interactive cards
- Card layout patterns for content organization

**Adaptation**: Customized card design for forum posts with author information, reply counts, and category badges. Integrated with website's color scheme and typography.

---

## 8. W3Schools - Forms Tutorial

**URL**: https://www.w3schools.com/howto/howto_css_login_form.asp (form styling patterns)

**Location Used**: `templates/forum.html`, `templates/forum-post.html`, and `static/styles-forum.css`

**Purpose**: Form styling for post creation and reply submission

**What Was Used**: 
- Form input and textarea styling patterns
- Form button styling
- Focus states for form elements
- Form layout and spacing

**Adaptation**: Applied form styling patterns to forum post creation and reply forms, customized with website colors and fonts.

---

## Updated Summary

**Total External Sources**: 8
- 5 Tutorials from W3Schools (search filter, dropdown filter, modal boxes, cards, forms)
- 1 Tutorial from GeeksforGeeks (canvas cropping)
- 1 Reference from MDN (canvas API documentation)
- 1 API Service (Unsplash - integration, not code sourcing)

---

*Document created for NEA project documentation purposes*

